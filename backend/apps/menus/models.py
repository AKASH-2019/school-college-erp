from django.db import models

from apps.accounts.models import Role
from apps.core.models import TimeStampedModel


class Menu(TimeStampedModel):
    """
    One row per sidebar entry. Rows with children are groups (no path);
    rows without children are screens and carry the permission flags.

    `audience` keeps the staff ERP menu separate from the student and parent
    portal menus.
    """

    class Audience(models.TextChoices):
        STAFF = "staff", "Staff"
        STUDENT = "student", "Student"
        PARENT = "parent", "Parent"

    name = models.CharField(max_length=120)
    code = models.CharField(max_length=200, unique=True, help_text="Stable key used by API and frontend.")
    parent = models.ForeignKey(
        "self", null=True, blank=True, on_delete=models.CASCADE, related_name="children"
    )
    path = models.CharField(max_length=200, blank=True, help_text="Frontend route, empty for groups.")
    icon = models.CharField(max_length=50, blank=True)
    order = models.PositiveIntegerField(default=0)
    audience = models.CharField(
        max_length=10, choices=Audience.choices, default=Audience.STAFF, db_index=True
    )
    is_active = models.BooleanField(default=True)
    is_implemented = models.BooleanField(
        default=False, help_text="False shows a 'coming soon' page in the frontend."
    )

    class Meta:
        ordering = ["audience", "order", "id"]

    def __str__(self):
        return self.name


class RoleMenuPermission(models.Model):
    role = models.ForeignKey(Role, on_delete=models.CASCADE, related_name="menu_permissions")
    menu = models.ForeignKey(Menu, on_delete=models.CASCADE, related_name="role_permissions")
    can_view = models.BooleanField(default=False)
    can_add = models.BooleanField(default=False)
    can_edit = models.BooleanField(default=False)
    can_delete = models.BooleanField(default=False)

    class Meta:
        unique_together = ("role", "menu")

    def __str__(self):
        return f"{self.role} → {self.menu}"
