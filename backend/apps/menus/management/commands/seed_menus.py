from django.core.management.base import BaseCommand
from django.db import transaction

from apps.accounts.models import Role
from apps.menus.menu_seed import build_portal_seed, build_staff_seed
from apps.menus.models import Menu, RoleMenuPermission

DEFAULT_ROLES = [
    # (code, name, description, is_system)
    (Role.SUPER_ADMIN, "Super Admin", "Full access to every module", True),
    ("principal", "Principal", "View access across the ERP", False),
    ("teacher", "Teacher", "Academic settings, attendance and grade book", False),
    ("accountant", "Accountant", "Accounting and fee collection", False),
]

# Default grants (code prefix -> flags). Edit later from the Menu Permission screen.
ROLE_DEFAULTS = {
    "principal": {"": "view"},  # empty prefix = everything
    "teacher": {
        "dashboard": "view",
        "basic-settings": "view",
        "student-attendance": "full",
        "grade-book-report": "full",
        "school-calendar": "view",
    },
    "accountant": {
        "dashboard": "view",
        "accounting-management": "full",
        "basic-settings.fees-structure": "full",
        "basic-settings.payment-schedule": "full",
    },
}


class Command(BaseCommand):
    help = "Create/update the ERP menu tree, portal menus and default roles. Safe to re-run."

    def add_arguments(self, parser):
        parser.add_argument(
            "--reset-role-defaults",
            action="store_true",
            help="Re-apply default permissions for principal/teacher/accountant.",
        )

    @transaction.atomic
    def handle(self, *args, **opts):
        staff_rows = build_staff_seed()
        portal_rows = build_portal_seed()

        by_code = {}
        created = updated = 0
        for row in staff_rows + portal_rows:
            parent = by_code.get(row["parent_code"]) if row["parent_code"] else None
            menu, was_created = Menu.objects.update_or_create(
                code=row["code"],
                defaults={
                    "name": row["name"],
                    "parent": parent,
                    "order": row["order"],
                    "icon": row["icon"],
                    "path": row["path"],
                    "audience": row.get("audience", "staff"),
                    "is_implemented": row["is_implemented"],
                },
            )
            by_code[row["code"]] = menu
            created += was_created
            updated += not was_created

        self.stdout.write(self.style.SUCCESS(f"Menus: {created} created, {updated} updated."))

        roles = {}
        for code, name, desc, is_system in DEFAULT_ROLES:
            role, was_created = Role.objects.get_or_create(
                code=code, defaults={"name": name, "description": desc, "is_system": is_system}
            )
            roles[code] = (role, was_created)
        self.stdout.write(self.style.SUCCESS(f"Roles ready: {', '.join(roles)}"))

        leaves = [
            m for m in Menu.objects.filter(audience="staff")
            if not m.children.exists()
        ]
        for code, grants in ROLE_DEFAULTS.items():
            role, was_created = roles[code]
            if not (was_created or opts["reset_role_defaults"]):
                continue
            for menu in leaves:
                level = None
                for prefix, lv in grants.items():
                    if prefix == "" or menu.code == prefix or menu.code.startswith(prefix + "."):
                        level = lv
                if not level:
                    continue
                full = level == "full"
                RoleMenuPermission.objects.update_or_create(
                    role=role,
                    menu=menu,
                    defaults={"can_view": True, "can_add": full, "can_edit": full, "can_delete": full},
                )
            self.stdout.write(f"  default permissions applied to {role.name}")
