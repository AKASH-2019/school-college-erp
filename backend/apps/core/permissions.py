"""
Menu-based permissions.

Every protected ViewSet declares `menu_code`: one Menu code, or a list of codes
when several screens share the same data (e.g. "Student List" and "Archived
Student List"). The DRF action is mapped to one of the four flags stored per
role on RoleMenuPermission: view / add / edit / delete. Access is granted when
ANY of the listed screens grants that flag.

- Super admins (role.code == "super_admin" or is_superuser) pass everything.
- Students and parents never reach staff endpoints guarded by menu codes.
"""

from rest_framework.permissions import SAFE_METHODS, BasePermission

ACTION_TO_FLAG = {
    "list": "view",
    "retrieve": "view",
    "create": "add",
    "update": "edit",
    "partial_update": "edit",
    "destroy": "delete",
}


def user_has_menu_perm(user, menu_code, flag="view"):
    if not user or not user.is_authenticated:
        return False
    if user.is_super_admin:
        return True
    if user.user_type != "staff" or not user.role_id:
        return False
    from apps.menus.models import RoleMenuPermission

    codes = [menu_code] if isinstance(menu_code, str) else list(menu_code)
    return RoleMenuPermission.objects.filter(
        role_id=user.role_id,
        menu__code__in=codes,
        menu__is_active=True,
        **{f"can_{flag}": True},
    ).exists()


class MenuPermission(BasePermission):
    message = "You do not have permission for this menu."

    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False

        get_code = getattr(view, "get_menu_code", None)
        code = get_code() if callable(get_code) else getattr(view, "menu_code", None)
        if not code:
            return True

        extra = getattr(view, "menu_action_flags", {}) or {}
        action = getattr(view, "action", None)
        flag = extra.get(action) or ACTION_TO_FLAG.get(action)
        if flag is None:
            flag = "view" if request.method in SAFE_METHODS else "edit"
        return user_has_menu_perm(request.user, code, flag)


class IsStaffUser(BasePermission):
    def has_permission(self, request, view):
        u = request.user
        return bool(u and u.is_authenticated and u.user_type == "staff")


class IsSuperAdmin(BasePermission):
    def has_permission(self, request, view):
        u = request.user
        return bool(u and u.is_authenticated and u.is_super_admin)
