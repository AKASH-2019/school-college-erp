from django.apps import AppConfig


class LibraryConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.library"
    label = "library"

    def ready(self):
        from apps.core.options import register_option

        from .models import Book

        register_option(
            "books",
            lambda: (
                {"id": b["id"], "name": f'{b["title"]} [{b["accession_no"]}]'}
                for b in Book.objects.filter(is_active=True).values("id", "title", "accession_no")
            ),
        )
