from django.contrib import admin

from .models import Menu, RoleMenuPermission


@admin.register(Menu)
class MenuAdmin(admin.ModelAdmin):
    list_display = ("name", "code", "parent", "path", "audience", "order", "is_active", "is_implemented")
    list_filter = ("audience", "is_active", "is_implemented")
    search_fields = ("name", "code")


@admin.register(RoleMenuPermission)
class RoleMenuPermissionAdmin(admin.ModelAdmin):
    list_display = ("role", "menu", "can_view", "can_add", "can_edit", "can_delete")
    list_filter = ("role",)
