from django.db.utils import OperationalError, ProgrammingError


def site_settings(request):
    try:
        from apps.core.models import SiteSettings
        settings_obj = SiteSettings.get_solo()
    except (OperationalError, ProgrammingError):
        settings_obj = None
    return {"site_settings": settings_obj}
