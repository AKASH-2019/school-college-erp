from django.apps import AppConfig


class HrConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.hr"
    label = "hr"
    verbose_name = "HR & Payroll"

    def ready(self):
        from apps.core.options import register_option

        from .models import Employee, Shift

        register_option(
            "employees",
            lambda: (
                {"id": e["id"], "name": f'{e["first_name"]} {e["last_name"]} ({e["employee_id"]})'.strip()}
                for e in Employee.objects.filter(status="active").values("id", "first_name", "last_name", "employee_id")
            ),
        )
        register_option(
            "teachers",
            lambda: (
                {"id": e["id"], "name": f'{e["first_name"]} {e["last_name"]}'.strip()}
                for e in Employee.objects.filter(status="active", is_teacher=True).values("id", "first_name", "last_name")
            ),
        )
        register_option("shifts", lambda: Shift.objects.filter(is_active=True).values("id", "name", "kind"))
