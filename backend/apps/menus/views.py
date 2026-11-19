from django.db import transaction
from django.shortcuts import get_object_or_404
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import Role
from apps.core.permissions import MenuPermission
from apps.core.viewsets import ERPModelViewSet

from .models import Menu, RoleMenuPermission
from .serializers import MenuSerializer, PermissionRowSerializer
from .services import build_tree


class MenuViewSet(ERPModelViewSet):
    menu_code = "master-settings.menu-create"
    queryset = Menu.objects.select_related("parent").all()
    serializer_class = MenuSerializer
    filterset_fields = ["audience", "parent", "is_active", "is_implemented"]
    search_fields = ["name", "code", "path"]
    ordering_fields = ["order", "name"]
    pagination_class = None

    @action(detail=False, methods=["get"])
    def tree(self, request):
        audience = request.query_params.get("audience", "staff")
        menus = list(Menu.objects.filter(audience=audience).order_by("order", "id"))
        return Response(build_tree(menus))


class RolePermissionView(APIView):
    """
    GET  /api/roles/<id>/permissions/  -> staff menu tree with this role's flags
    PUT  /api/roles/<id>/permissions/  -> [{menu, can_view, can_add, can_edit, can_delete}, ...]
    """

    permission_classes = [MenuPermission]
    menu_code = "master-settings.menu-permission"

    def get(self, request, role_id):
        role = get_object_or_404(Role, pk=role_id)
        menus = list(Menu.objects.filter(audience="staff", is_active=True).order_by("order", "id"))
        perms = {p.menu_id: p for p in RoleMenuPermission.objects.filter(role=role)}
        tree = build_tree(menus)

        def attach(nodes):
            for n in nodes:
                if n["children"]:
                    attach(n["children"])
                else:
                    p = perms.get(n["id"])
                    full = role.is_super_admin
                    n["can_view"] = full or bool(p and p.can_view)
                    n["can_add"] = full or bool(p and p.can_add)
                    n["can_edit"] = full or bool(p and p.can_edit)
                    n["can_delete"] = full or bool(p and p.can_delete)

        attach(tree)
        return Response(
            {"role": {"id": role.id, "name": role.name, "is_super_admin": role.is_super_admin}, "tree": tree}
        )

    def put(self, request, role_id):
        role = get_object_or_404(Role, pk=role_id)
        if role.is_super_admin:
            raise ValidationError("Super Admin always has full access; its permissions can't be edited.")

        s = PermissionRowSerializer(data=request.data, many=True)
        s.is_valid(raise_exception=True)
        valid_ids = set(Menu.objects.filter(audience="staff").values_list("id", flat=True))

        with transaction.atomic():
            for row in s.validated_data:
                if row["menu"] not in valid_ids:
                    continue
                # Any action implies view.
                if row["can_add"] or row["can_edit"] or row["can_delete"]:
                    row["can_view"] = True
                RoleMenuPermission.objects.update_or_create(
                    role=role,
                    menu_id=row["menu"],
                    defaults={k: row[k] for k in ("can_view", "can_add", "can_edit", "can_delete")},
                )
        return self.get(request, role_id)

    # map PUT to the "edit" flag of the Menu Permission screen
    menu_action_flags = {}

    def initial(self, request, *args, **kwargs):
        self.action = "update" if request.method == "PUT" else "retrieve"
        super().initial(request, *args, **kwargs)
