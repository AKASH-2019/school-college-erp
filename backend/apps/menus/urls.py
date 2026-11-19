from django.urls import path
from rest_framework.routers import DefaultRouter

from .views import MenuViewSet, RolePermissionView

router = DefaultRouter()
router.register("menus", MenuViewSet, basename="menu")

urlpatterns = [
    path("roles/<int:role_id>/permissions/", RolePermissionView.as_view(), name="role-permissions"),
] + router.urls
