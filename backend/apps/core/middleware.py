import threading
from django.forms.models import model_to_dict

_local = threading.local()


def get_current_request():
    return getattr(_local, "request", None)


def get_client_ip(request):
    if not request:
        return None
    xff = request.META.get("HTTP_X_FORWARDED_FOR")
    if xff:
        return xff.split(",")[0].strip()
    return request.META.get("REMOTE_ADDR")


def serialize_instance(instance):
    if instance is None:
        return None
    data = {}
    for field in instance._meta.fields:
        val = getattr(instance, field.attname)
        if hasattr(val, "isoformat"):
            val = val.isoformat()
        elif not isinstance(val, (str, int, float, bool, list, dict, type(None))):
            val = str(val)
        data[field.name] = val
    return data


def record_audit_event(action, instance, before_json=None, after_json=None, actor=None, ip=None):
    from apps.core.models import AuditLog

    request = get_current_request()
    if actor is None and request is not None and getattr(request, "user", None) and request.user.is_authenticated:
        actor = request.user
    if ip is None:
        ip = get_client_ip(request)

    AuditLog.objects.create(
        actor=actor,
        action=action,
        model=instance._meta.label_lower,
        object_id=str(instance.pk),
        before_json=before_json,
        after_json=after_json,
        ip=ip,
    )


class AuditLogMiddleware:
    """Stores current request in thread-local for admin audit logging and marks admin mutations."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        _local.request = request
        try:
            response = self.get_response(request)
        finally:
            _local.request = None
        return response
