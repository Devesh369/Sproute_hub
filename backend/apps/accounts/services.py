import random
import re
from django.core.cache import cache
from apps.accounts.models import normalize_phone
from apps.notify.tasks import send_otp_sms

OTP_TTL_SECONDS = 300  # 5 minutes
OTP_RATE_LIMIT = 3
OTP_RATE_WINDOW_SECONDS = 600  # 10 minutes


def is_valid_indian_phone(raw_phone: str) -> bool:
    digits = normalize_phone(raw_phone)
    return bool(re.fullmatch(r"[6-9]\d{9}", digits))


def send_guest_otp(raw_phone: str) -> tuple[bool, str, str | None]:
    """
    Generate and send a 6-digit OTP via Celery + MSG91.
    Rate limited to 3 OTPs per 10 minutes per phone.
    Returns (ok, message, otp_for_dev_only).
    """
    if not is_valid_indian_phone(raw_phone):
        return False, "Please enter a valid 10-digit Indian mobile number.", None

    phone = normalize_phone(raw_phone)
    rate_key = f"otp_rate:{phone}"
    count = cache.get(rate_key, 0)
    if count >= OTP_RATE_LIMIT:
        return False, "Too many OTP requests. Please wait 10 minutes before trying again.", None

    otp = f"{random.randint(100000, 999999)}"
    otp_key = f"otp_code:{phone}"
    cache.set(otp_key, otp, timeout=OTP_TTL_SECONDS)
    if count == 0:
        cache.set(rate_key, 1, timeout=OTP_RATE_WINDOW_SECONDS)
    else:
        try:
            cache.incr(rate_key)
        except ValueError:
            cache.set(rate_key, count + 1, timeout=OTP_RATE_WINDOW_SECONDS)

    send_otp_sms.delay(phone, otp)
    return True, "OTP sent successfully.", otp


def verify_guest_otp(raw_phone: str, otp_code: str) -> tuple[bool, str]:
    if not is_valid_indian_phone(raw_phone):
        return False, "Please enter a valid 10-digit Indian mobile number."
    phone = normalize_phone(raw_phone)
    otp_key = f"otp_code:{phone}"
    expected = cache.get(otp_key)
    if expected is None:
        return False, "OTP has expired or was not requested. Please request a new OTP."
    if str(otp_code).strip() != str(expected):
        return False, "Invalid OTP. Please check and try again."
    cache.delete(otp_key)
    return True, "OTP verified."
