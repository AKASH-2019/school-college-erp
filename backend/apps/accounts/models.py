from django.contrib.auth.models import AbstractUser, UserManager
from django.db import models

from apps.core.models import TimeStampedModel


class Role(TimeStampedModel):
    """
    Staff roles (Super Admin, Principal, Teacher, Accountant, ...).
    Menu access per role lives in menus.RoleMenuPermission.
    Students and parents don't use roles; their access comes from user_type.
    """

    SUPER_ADMIN = "super_admin"

    name = models.CharField(max_length=100, unique=True)
    code = models.SlugField(max_length=50, unique=True)
    description = models.CharField(max_length=255, blank=True)
    is_system = models.BooleanField(
        default=False, help_text="System roles cannot be deleted."
    )
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name

    @property
    def is_super_admin(self):
        return self.code == self.SUPER_ADMIN


class User(AbstractUser):
    class UserType(models.TextChoices):
        STAFF = "staff", "Staff"
        STUDENT = "student", "Student"
        PARENT = "parent", "Parent"

    user_type = models.CharField(
        max_length=10, choices=UserType.choices, default=UserType.STAFF, db_index=True
    )
    role = models.ForeignKey(
        Role,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="users",
        help_text="Required for staff, empty for students and parents.",
    )
    phone = models.CharField(max_length=20, blank=True)
    photo = models.ImageField(upload_to="users/", null=True, blank=True)

    objects = UserManager()

    class Meta:
        ordering = ["username"]

    def __str__(self):
        return self.get_full_name() or self.username

    @property
    def is_super_admin(self):
        if self.is_superuser:
            return True
        return (
            self.user_type == self.UserType.STAFF
            and self.role_id is not None
            and self.role.code == Role.SUPER_ADMIN
        )
