from django.apps import AppConfig


class AcademicsConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.academics"
    label = "academics"

    def ready(self):
        from apps.accounts.models import Role
        from apps.core.options import register_option

        from .models import AcademicSession, SchoolClass, Section, Subject, SubjectType

        register_option(
            "sessions", lambda: AcademicSession.objects.filter(is_active=True).values("id", "name", "is_current")
        )
        register_option("classes", lambda: SchoolClass.objects.filter(is_active=True).values("id", "name", "code"))
        register_option(
            "sections",
            lambda: (
                {"id": s["id"], "name": f'{s["school_class__name"]} - {s["name"]}', "school_class_id": s["school_class_id"]}
                for s in Section.objects.filter(is_active=True).values("id", "name", "school_class_id", "school_class__name")
            ),
        )
        register_option("subject_types", lambda: SubjectType.objects.filter(is_active=True).values("id", "name"))
        register_option("subjects", lambda: Subject.objects.filter(is_active=True).values("id", "name", "code"))
        register_option("roles", lambda: Role.objects.filter(is_active=True).values("id", "name", "code"))
