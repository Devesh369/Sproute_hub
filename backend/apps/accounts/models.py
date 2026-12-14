import re
import pyotp
from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from django.db import models
from django.utils import timezone


def normalize_phone(raw_phone: str) -> str:
    digits = re.sub(r"\D", "", raw_phone or "")
    if len(digits) == 12 and digits.startswith("91"):
        digits = digits[2:]
    elif len(digits) == 11 and digits.startswith("0"):
        digits = digits[1:]
    return digits


class UserManager(BaseUserManager):
    def create_user(self, phone, password=None, **extra_fields):
        if not phone:
            raise ValueError("Phone number is required")
        phone = normalize_phone(phone)
        user = self.model(phone=phone, **extra_fields)
        if password:
            user.set_password(password)
        else:
            user.set_unusable_password()
        user.save(using=self._db)
        return user

    def create_superuser(self, phone, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        extra_fields.setdefault("role", User.ROLE_OWNER)
        extra_fields.setdefault("name", "Owner")
        return self.create_user(phone, password, **extra_fields)


class User(AbstractBaseUser, PermissionsMixin):
    ROLE_OWNER = "owner"
    ROLE_MANAGER = "manager"
    ROLE_STAFF = "staff"
    ROLE_EDITOR = "editor"
    ROLE_APP_ADMIN = "app_admin"
    ROLE_GUEST = "guest"

    ROLE_CHOICES = [
        (ROLE_OWNER, "Owner"),
        (ROLE_MANAGER, "Manager"),
        (ROLE_STAFF, "Staff"),
        (ROLE_EDITOR, "Editor"),
        (ROLE_APP_ADMIN, "App Admin"),
        (ROLE_GUEST, "Guest"),
    ]

    STAFF_ROLES = {ROLE_OWNER, ROLE_MANAGER, ROLE_STAFF, ROLE_EDITOR, ROLE_APP_ADMIN}
    TWO_FA_REQUIRED_ROLES = {ROLE_OWNER, ROLE_MANAGER, ROLE_APP_ADMIN}

    phone = models.CharField(max_length=15, unique=True)
    name = models.CharField(max_length=120, blank=True, default="")
    email = models.EmailField(blank=True, null=True)
    birthday = models.DateField(blank=True, null=True)
    diet_tags = models.JSONField(default=list, blank=True)
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default=ROLE_GUEST)
    consent_whatsapp = models.BooleanField(default=False)
    consent_push = models.BooleanField(default=False)

    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)
    date_joined = models.DateTimeField(default=timezone.now)

    objects = UserManager()

    USERNAME_FIELD = "phone"
    REQUIRED_FIELDS = ["name"]

    class Meta:
        db_table = "users"
        ordering = ["-date_joined"]

    def save(self, *args, **kwargs):
        self.phone = normalize_phone(self.phone)
        if self.role in self.STAFF_ROLES:
            self.is_staff = True
        super().save(*args, **kwargs)

    @property
    def requires_2fa(self) -> bool:
        return self.role in self.TWO_FA_REQUIRED_ROLES

    def __str__(self):
        return f"{self.name or self.phone} ({self.get_role_display()})"


class StaffProfile(models.Model):
    MAX_FAILED_ATTEMPTS = 5
    LOCKOUT_MINUTES = 15

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="staff_profile")
    totp_secret = models.CharField(max_length=64, default=pyotp.random_base32)
    totp_enabled = models.BooleanField(default=True)
    failed_login_attempts = models.PositiveIntegerField(default=0)
    locked_until = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "staff_profiles"

    def is_locked(self) -> bool:
        if self.locked_until and timezone.now() < self.locked_until:
            return True
        if self.locked_until and timezone.now() >= self.locked_until:
            self.locked_until = None
            self.failed_login_attempts = 0
            self.save(update_fields=["locked_until", "failed_login_attempts"])
        return False

    def record_failure(self):
        self.failed_login_attempts += 1
        if self.failed_login_attempts >= self.MAX_FAILED_ATTEMPTS:
            self.locked_until = timezone.now() + timezone.timedelta(minutes=self.LOCKOUT_MINUTES)
        self.save(update_fields=["failed_login_attempts", "locked_until"])

    def reset_failures(self):
        if self.failed_login_attempts or self.locked_until:
            self.failed_login_attempts = 0
            self.locked_until = None
            self.save(update_fields=["failed_login_attempts", "locked_until"])

    def verify_totp(self, code: str) -> bool:
        if not self.totp_secret or not code:
            return False
        totp = pyotp.TOTP(self.totp_secret)
        return totp.verify(str(code).strip(), valid_window=1)

    def __str__(self):
        return f"StaffProfile({self.user.phone})"
