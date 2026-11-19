from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from .models import Role, User


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = ("username", "get_full_name", "user_type", "role", "is_active")
    list_filter = ("user_type", "role", "is_active")
    fieldsets = BaseUserAdmin.fieldsets + (
        ("ERP", {"fields": ("user_type", "role", "phone", "photo")}),
    )
    add_fieldsets = BaseUserAdmin.add_fieldsets + (
        ("ERP", {"fields": ("user_type", "role", "phone")}),
    )


@admin.register(Role)
class RoleAdmin(admin.ModelAdmin):
    list_display = ("name", "code", "is_system", "is_active")
    prepopulated_fields = {"code": ("name",)}
