from collections import defaultdict

from .models import Menu, RoleMenuPermission

FLAGS = ("view", "add", "edit", "delete")


def _menus_for_audience(audience):
    return list(
        Menu.objects.filter(audience=audience, is_active=True).order_by("order", "id")
    )


def permission_map(user):
    """{menu_code: {view, add, edit, delete}} for every screen the user may open."""
    if not user.is_authenticated:
        return {}

    if user.user_type != "staff":
        # Students and parents: read-only access to their portal menus.
        return {
            m.code: {"view": True, "add": False, "edit": False, "delete": False}
            for m in _menus_for_audience(user.user_type)
        }

    if user.is_super_admin:
        return {
            m.code: {f: True for f in FLAGS}
            for m in _menus_for_audience(Menu.Audience.STAFF)
        }

    if not user.role_id:
        return {}

    rows = RoleMenuPermission.objects.filter(
        role_id=user.role_id, menu__is_active=True, can_view=True
    ).select_related("menu")
    return {
        r.menu.code: {
            "view": r.can_view,
            "add": r.can_add,
            "edit": r.can_edit,
            "delete": r.can_delete,
        }
        for r in rows
    }


def _serialize(menu):
    return {
        "id": menu.id,
        "name": menu.name,
        "code": menu.code,
        "path": menu.path,
        "icon": menu.icon,
        "is_implemented": menu.is_implemented,
        "children": [],
    }


def build_tree(menus, visible_codes=None):
    """Nest a flat menu list. If visible_codes is given, keep only those
    screens plus the groups that still have something visible under them."""
    children = defaultdict(list)
    for m in menus:
        children[m.parent_id].append(m)

    def walk(parent_id):
        out = []
        for m in children.get(parent_id, []):
            node = _serialize(m)
            node["children"] = walk(m.id)
            is_group = bool(children.get(m.id))
            if is_group:
                if node["children"]:
                    out.append(node)
            elif visible_codes is None or m.code in visible_codes:
                out.append(node)
        return out

    return walk(None)


def build_menu_tree(user):
    audience = "staff" if user.user_type == "staff" else user.user_type
    menus = _menus_for_audience(audience)
    visible = set(permission_map(user).keys())
    return build_tree(menus, visible)
