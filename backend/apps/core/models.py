from django.conf import settings
from django.db import models


def default_opening_hours():
    return {
        "monday": {"open": "08:30", "close": "22:30", "closed": False},
        "tuesday": {"open": "08:30", "close": "22:30", "closed": False},
        "wednesday": {"open": "08:30", "close": "22:30", "closed": False},
        "thursday": {"open": "08:30", "close": "22:30", "closed": False},
        "friday": {"open": "08:30", "close": "23:00", "closed": False},
        "saturday": {"open": "08:30", "close": "23:30", "closed": False},
        "sunday": {"open": "08:30", "close": "23:00", "closed": False},
    }


def default_social_links():
    return {
        "instagram": "https://instagram.com/sproutehub",
        "facebook": "https://facebook.com/sproutehub",
    }


class SiteSettings(models.Model):
    cafe_name = models.CharField(max_length=120, default="Sproute Hub")
    tagline = models.CharField(max_length=255, default="Row House Cafe & Specialty Kitchen")
    opening_hours = models.JSONField(default=default_opening_hours)
    address = models.TextField(default="14 Heritage Row House, Navrangpura, Ahmedabad 380009")
    phone = models.CharField(max_length=20, default="+91 98765 43210")
    whatsapp_number = models.CharField(max_length=20, default="919876543210")
    email = models.EmailField(default="hello@sproutecafe.com")
    google_maps_url = models.URLField(default="https://maps.google.com/?q=Sproute+Hub+Ahmedabad")
    google_review_url = models.URLField(blank=True, default="https://g.page/r/sproutecafe/review")
    fssai_number = models.CharField(max_length=40, default="10724000000000 (verify)")
    social_links = models.JSONField(default=default_social_links)
    gst_percent = models.DecimalField(max_digits=5, decimal_places=2, default=5.00, help_text="5% verify with CA")
    whatsapp_template = models.TextField(
        default="Hi {name}, your Sproute Hub booking {ref} is confirmed! See you soon."
    )
    sms_template = models.TextField(
        default="Sproute Hub: Hi {name}, ref {ref} confirmed. Thank you!"
    )
    email_template = models.TextField(
        default="Hello {name},\n\nYour request ({ref}) at Sproute Hub is confirmed.\n\nWarmly,\nSproute Hub"
    )
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "site_settings"
        verbose_name_plural = "Site Settings"

    @classmethod
    def get_solo(cls):
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj

    def __str__(self):
        return self.cafe_name


class Holiday(models.Model):
    date = models.DateField(unique=True)
    reason = models.CharField(max_length=200)

    class Meta:
        db_table = "holidays"
        ordering = ["date"]

    def __str__(self):
        return f"{self.date} - {self.reason}"


class AuditLog(models.Model):
    ACTION_CREATE = "create"
    ACTION_UPDATE = "update"
    ACTION_DELETE = "delete"
    ACTION_CHOICES = [
        (ACTION_CREATE, "Create"),
        (ACTION_UPDATE, "Update"),
        (ACTION_DELETE, "Delete"),
    ]

    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="audit_logs",
    )
    action = models.CharField(max_length=20, choices=ACTION_CHOICES)
    model = models.CharField(max_length=100)
    object_id = models.CharField(max_length=64)
    before_json = models.JSONField(null=True, blank=True)
    after_json = models.JSONField(null=True, blank=True)
    ip = models.GenericIPAddressField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "audit_log"
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.action} {self.model}#{self.object_id}"
