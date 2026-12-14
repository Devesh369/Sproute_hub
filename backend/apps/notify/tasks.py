import logging
import requests
from celery import shared_task
from django.conf import settings

logger = logging.getLogger(__name__)


@shared_task(name="notify.send_otp_sms")
def send_otp_sms(phone: str, otp: str) -> dict:
    """Send 6-digit OTP via MSG91 SMS API (or log in local/dev when key is absent)."""
    auth_key = getattr(settings, "MSG91_AUTH_KEY", "")
    template_id = getattr(settings, "MSG91_TEMPLATE_ID", "")
    if not auth_key or not template_id:
        logger.info("[MSG91-DEV] OTP %s for +91%s", otp, phone)
        return {"status": "dev_logged", "phone": phone}

    url = "https://control.msg91.com/api/v5/otp"
    headers = {"authkey": auth_key, "Content-Type": "application/json"}
    payload = {
        "template_id": template_id,
        "mobile": f"91{phone}",
        "otp": otp,
    }
    resp = requests.post(url, json=payload, headers=headers, timeout=10)
    resp.raise_for_status()
    return {"status": "sent", "phone": phone, "response": resp.json()}
