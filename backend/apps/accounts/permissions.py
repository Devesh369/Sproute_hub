from functools import wraps
from django.http import HttpResponseForbidden
from django.shortcuts import redirect
from apps.accounts.models import User

# Permission matrix matching DOCX specification
PERMISSION_MATRIX = {
    "users": {User.ROLE_OWNER, User.ROLE_MANAGER, User.ROLE_APP_ADMIN},
    "settings": {User.ROLE_OWNER, User.ROLE_MANAGER, User.ROLE_APP_ADMIN},
    "audit_logs": {User.ROLE_OWNER, User.ROLE_MANAGER, User.ROLE_APP_ADMIN},
    "menu": {User.ROLE_OWNER, User.ROLE_MANAGER, User.ROLE_EDITOR, User.ROLE_APP_ADMIN},
    "content": {User.ROLE_OWNER, User.ROLE_MANAGER, User.ROLE_EDITOR, User.ROLE_APP_ADMIN},
    "dashboard": User.STAFF_ROLES,
    "app_admin": {User.ROLE_OWNER, User.ROLE_APP_ADMIN},
}


def has_module_permission(user, module: str) -> bool:
    if not user or not user.is_authenticated or not user.is_active:
        return False
    if user.is_superuser:
        return True
    allowed_roles = PERMISSION_MATRIX.get(module, set())
    return user.role in allowed_roles


def staff_module_required(module: str, login_url="/webadmin/login/"):
    def decorator(view_func):
        @wraps(view_func)
        def _wrapped(request, *args, **kwargs):
            if not request.user.is_authenticated:
                return redirect(f"{login_url}?next={request.path}")
            if request.user.role not in User.STAFF_ROLES and not request.user.is_superuser:
                return HttpResponseForbidden("Staff access required.")
            if request.user.requires_2fa and not request.session.get("2fa_verified", False):
                return redirect("/webadmin/2fa/")
            if not has_module_permission(request.user, module):
                return HttpResponseForbidden("You do not have permission to access this module.")
            return view_func(request, *args, **kwargs)

        return _wrapped

    return decorator
