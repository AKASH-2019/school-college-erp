from django.apps import AppConfig


class InventoryConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.inventory"
    label = "inventory"

    def ready(self):
        from apps.core.options import register_option

        from .models import Item, Supplier

        register_option(
            "items",
            lambda: (
                {"id": i["id"], "name": f'{i["name"]} ({i["code"]})', "unit_price": i["unit_price"]}
                for i in Item.objects.filter(is_active=True).values("id", "name", "code", "unit_price")
            ),
        )
        register_option("suppliers", lambda: Supplier.objects.filter(is_active=True).values("id", "name"))
