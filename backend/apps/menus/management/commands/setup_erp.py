import getpass

from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError

from apps.accounts.models import Role, User


class Command(BaseCommand):
    help = "First-time setup: seed menus and roles, then create the super admin user."

    def add_arguments(self, parser):
        parser.add_argument("--username", default="admin")
        parser.add_argument("--password", help="Prompted if omitted.")
        parser.add_argument("--email", default="")

    def handle(self, *args, **opts):
        call_command("seed_menus")

        username = opts["username"]
        if User.objects.filter(username=username).exists():
            self.stdout.write(f"User '{username}' already exists, skipping.")
            return

        password = opts["password"]
        if not password:
            password = getpass.getpass(f"Password for {username}: ")
            if not password:
                raise CommandError("Password cannot be empty.")

        role = Role.objects.get(code=Role.SUPER_ADMIN)
        User.objects.create_superuser(
            username=username,
            email=opts["email"],
            password=password,
            user_type=User.UserType.STAFF,
            role=role,
            first_name="Super",
            last_name="Admin",
        )
        self.stdout.write(self.style.SUCCESS(f"Super admin '{username}' created."))
