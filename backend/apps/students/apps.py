from django.apps import AppConfig


class StudentsConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.students"
    label = "students"

    def ready(self):
        from apps.core.options import register_option

        from .models import Student

        register_option(
            "students",
            lambda: (
                {
                    "id": s["id"],
                    "name": f'{s["first_name"]} {s["last_name"]} ({s["admission_no"]})'.replace("  ", " "),
                    "school_class_id": s["school_class_id"],
                    "section_id": s["section_id"],
                }
                for s in Student.objects.filter(status="active").values(
                    "id", "first_name", "last_name", "admission_no", "school_class_id", "section_id"
                )
            ),
        )
