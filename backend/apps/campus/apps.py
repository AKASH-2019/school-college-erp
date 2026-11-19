from django.apps import AppConfig


class CampusConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.campus"
    label = "campus"
    verbose_name = "Campus life & exams"

    def ready(self):
        from apps.core.options import register_option

        from .models import Activity, CafeteriaItem, Exam

        register_option("exams", lambda: Exam.objects.values("id", "name", "school_class_id"))
        register_option("activities", lambda: Activity.objects.values("id", "name"))
        register_option(
            "cafeteria_items",
            lambda: CafeteriaItem.objects.filter(is_available=True).values("id", "name", "price"),
        )
