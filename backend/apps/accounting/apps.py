from django.apps import AppConfig


class AccountingConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.accounting"
    label = "accounting"

    def ready(self):
        from apps.core.options import register_option

        from .models import Account

        register_option(
            "accounts",
            lambda: (
                {"id": a["id"], "name": f'{a["code"]} · {a["name"]}', "account_type": a["account_type"]}
                for a in Account.objects.filter(is_active=True, is_group=False).values("id", "code", "name", "account_type")
            ),
        )
        register_option(
            "account_groups",
            lambda: (
                {"id": a["id"], "name": f'{a["code"]} · {a["name"]}'}
                for a in Account.objects.filter(is_active=True, is_group=True).values("id", "code", "name")
            ),
        )
