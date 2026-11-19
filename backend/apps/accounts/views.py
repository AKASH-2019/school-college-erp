from rest_framework import generics, status
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.views import TokenObtainPairView

from apps.core.viewsets import ERPModelViewSet
from apps.menus.services import build_menu_tree, permission_map

from .models import Role, User
from .serializers import (
    ChangePasswordSerializer,
    LoginSerializer,
    RoleSerializer,
    UserSerializer,
)


class LoginView(TokenObtainPairView):
    serializer_class = LoginSerializer


class MeView(APIView):
    """Current user + the sidebar menu tree + per-menu permission flags."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = request.user
        return Response(
            {
                "user": UserSerializer(user).data,
                "menus": build_menu_tree(user),
                "permissions": permission_map(user),
            }
        )


class ChangePasswordView(generics.GenericAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = ChangePasswordSerializer

    def post(self, request):
        s = self.get_serializer(data=request.data)
        s.is_valid(raise_exception=True)
        request.user.set_password(s.validated_data["new_password"])
        request.user.save(update_fields=["password"])
        return Response({"detail": "Password changed."}, status=status.HTTP_200_OK)


class RoleViewSet(ERPModelViewSet):
    menu_code = "master-settings.role-list"
    queryset = Role.objects.all()
    serializer_class = RoleSerializer
    search_fields = ["name", "code"]
    filterset_fields = ["is_active"]
    ordering_fields = ["name", "code"]

    def perform_destroy(self, instance):
        if instance.is_system:
            raise ValidationError("System roles cannot be deleted.")
        if instance.users.exists():
            raise ValidationError("This role is assigned to users. Reassign them first.")
        instance.delete()


class UserViewSet(ERPModelViewSet):
    queryset = User.objects.select_related("role").all()
    serializer_class = UserSerializer
    search_fields = ["username", "first_name", "last_name", "email", "phone"]
    filterset_fields = ["user_type", "role", "is_active"]
    ordering_fields = ["username", "first_name", "date_joined", "last_login"]

    def get_menu_code(self):
        # "Create User" is its own menu item, so creating checks that menu.
        if self.action == "create":
            return [
                "master-settings.create-user",
                "student-management.parents-credentials",
                "student-management.students-credentials",
            ]
        return [
            "master-settings.user-list",
            "master-settings.parent-student-user-list",
            "student-management.parents-credentials",
            "student-management.students-credentials",
        ]

    def _guard_super_admin(self, target, data=None):
        me = self.request.user
        if target.is_super_admin and not me.is_super_admin:
            raise ValidationError("Only a super admin can modify a super admin.")
        role_id = (data or {}).get("role")
        if role_id and not me.is_super_admin:
            if Role.objects.filter(pk=role_id, code=Role.SUPER_ADMIN).exists():
                raise ValidationError("Only a super admin can grant the Super Admin role.")

    def create(self, request, *args, **kwargs):
        role_id = request.data.get("role")
        if role_id and not request.user.is_super_admin:
            if Role.objects.filter(pk=role_id, code=Role.SUPER_ADMIN).exists():
                raise ValidationError("Only a super admin can grant the Super Admin role.")
        return super().create(request, *args, **kwargs)

    def update(self, request, *args, **kwargs):
        self._guard_super_admin(self.get_object(), request.data)
        return super().update(request, *args, **kwargs)

    def perform_destroy(self, instance):
        if instance == self.request.user:
            raise ValidationError("You cannot delete your own account.")
        self._guard_super_admin(instance)
        instance.delete()
