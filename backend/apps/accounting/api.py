from decimal import Decimal

from django.db.models import Sum
from django.urls import path
from django.utils import timezone
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.core.permissions import MenuPermission
from apps.core.resources import Resource, build_urls

from .models import Account, Budget, FeeCollection, FeeStructure, PaymentSchedule, Voucher

AC = "accounting-management."
RPT = AC + "acc-report."


def post_voucher(v, request):
    if v.is_posted:
        raise ValidationError("Already posted.")
    v.is_posted = True
    v.posted_at = timezone.now()


def unpost_voucher(v, request):
    if not v.is_posted:
        raise ValidationError("This voucher isn't posted.")
    v.is_posted = False
    v.posted_at = None


VOUCHER_MENUS = [
    AC + "payment-voucher.cash-payment-create", AC + "payment-voucher.cash-payment-list",
    AC + "payment-voucher.bank-payment-create", AC + "payment-voucher.bank-payment-list",
    AC + "receive-voucher.cash-receive-create", AC + "receive-voucher.cash-receive-list",
    AC + "receive-voucher.bank-receive-create", AC + "receive-voucher.bank-receive-list",
    AC + "receive-voucher.bank-receive-bulk", AC + "receive-voucher.cash-receive-bulk",
    AC + "journal-voucher.create-journal-voucher", AC + "journal-voucher.journal-voucher-list",
    AC + "journal-voucher.provision-bulkjv", AC + "contra-voucher",
    AC + "post-voucher", AC + "unpost-voucher", AC + "accounts-dashboard",
    RPT + "show-voucher", RPT + "accounts-transaction", RPT + "ledger-details", RPT + "receive-and-payment",
]

RESOURCES = [
    Resource(
        "accounts",
        Account,
        menu=[AC + "chart-of-accounts", AC + "chart-of-accounts-tree", RPT + "group-details"],
        search=["code", "name"],
        filters={"account_type": ["exact"], "is_group": ["exact"], "parent": ["exact"], "is_active": ["exact"]},
        select=["parent"],
    ),
    Resource(
        "vouchers",
        Voucher,
        menu=VOUCHER_MENUS,
        search=["voucher_no", "reference", "narration", "paid_to_received_from"],
        filters={
            "voucher_type": ["exact", "in"], "is_posted": ["exact"], "date": ["gte", "lte"],
            "debit_account": ["exact"], "credit_account": ["exact"],
        },
        select=["debit_account", "credit_account"],
        read_only=["is_posted", "posted_at"],
        transitions={"post": post_voucher, "unpost": unpost_voucher},
    ),
    Resource(
        "budgets",
        Budget,
        menu=[AC + "budget.budget-entry", AC + "budget.budget-list", AC + "budget.budget-report"],
        search=["account__name", "account__code", "remarks"],
        filters={"session": ["exact"], "account": ["exact"], "account__account_type": ["exact"]},
        select=["session", "account"],
    ),
    Resource(
        "fee-structures",
        FeeStructure,
        menu=["basic-settings.fees-structure"],
        search=["fee_head__name", "school_class__name"],
        filters={"session": ["exact"], "school_class": ["exact"], "fee_head": ["exact"], "frequency": ["exact"]},
        select=["session", "school_class", "fee_head"],
    ),
    Resource(
        "payment-schedules",
        PaymentSchedule,
        menu=["basic-settings.payment-schedule"],
        search=["title", "remarks"],
        filters={"session": ["exact"], "fee_head": ["exact"], "due_date": ["gte", "lte"]},
        select=["session", "fee_head"],
    ),
    Resource(
        "fee-collections",
        FeeCollection,
        menu=[
            AC + "student-resource.student-resource-create", AC + "student-resource.student-resource-list",
            AC + "student-resource.student-resource-report", RPT + "student-collection-report",
            RPT + "student-provision-report", RPT + "outstanding-balance-report",
            "email-notification.payment-due-list",
        ],
        search=["receipt_no", "student__first_name", "student__last_name", "student__admission_no", "transaction_ref"],
        filters={
            "student": ["exact"], "fee_head": ["exact"], "status": ["exact"], "method": ["exact"],
            "month": ["gte", "lte"], "paid_on": ["gte", "lte"], "student__school_class": ["exact"],
        },
        select=["student", "fee_head"],
        transitions={"mark_paid": {"status": "paid", "paid_on": "__today__"}},
    ),
]


class FinancialReportView(APIView):
    """
    GET /api/accounting/reports/<kind>/?start=YYYY-MM-DD&end=YYYY-MM-DD
    kind: trial-balance | income-statement | balance-sheet
    Uses posted vouchers only.
    """

    permission_classes = [MenuPermission]
    MENUS = {
        "trial-balance": RPT + "trial-balance",
        "income-statement": RPT + "income-statement",
        "balance-sheet": RPT + "balance-sheet",
    }

    def get_menu_code(self):
        return self.MENUS.get(self.kwargs.get("kind"), RPT + "trial-balance")

    def initial(self, request, *args, **kwargs):
        self.action = "list"
        super().initial(request, *args, **kwargs)

    def get(self, request, kind):
        if kind not in self.MENUS:
            raise ValidationError("Unknown report.")
        vq = Voucher.objects.filter(is_posted=True)
        start, end = request.query_params.get("start"), request.query_params.get("end")
        if start:
            vq = vq.filter(date__gte=start)
        if end:
            vq = vq.filter(date__lte=end)
        dr = dict(vq.values_list("debit_account").annotate(s=Sum("amount")))
        cr = dict(vq.values_list("credit_account").annotate(s=Sum("amount")))

        rows = []
        for a in Account.objects.filter(is_group=False).order_by("code"):
            d, c = dr.get(a.id) or Decimal("0"), cr.get(a.id) or Decimal("0")
            opening = a.opening_balance if kind != "income-statement" else Decimal("0")
            # natural balance: debit-side for assets/expenses, credit-side otherwise
            if a.account_type in ("asset", "expense"):
                balance = opening + d - c
            else:
                balance = opening + c - d
            if not (d or c or opening):
                continue
            rows.append({
                "account_id": a.id, "code": a.code, "name": a.name, "type": a.account_type,
                "debit": d, "credit": c, "opening": opening, "balance": balance,
            })

        if kind == "trial-balance":
            out = []
            for r in rows:
                debit_side = r["type"] in ("asset", "expense")
                out.append({**r, "tb_debit": r["balance"] if debit_side else 0, "tb_credit": 0 if debit_side else r["balance"]})
            return Response({
                "rows": out,
                "totals": {"debit": sum(r["tb_debit"] for r in out), "credit": sum(r["tb_credit"] for r in out)},
            })

        if kind == "income-statement":
            income = [r for r in rows if r["type"] == "income"]
            expense = [r for r in rows if r["type"] == "expense"]
            ti, te = sum(r["balance"] for r in income), sum(r["balance"] for r in expense)
            return Response({"income": income, "expense": expense,
                             "totals": {"income": ti, "expense": te, "net": ti - te}})

        # balance sheet; current-period profit joins equity
        profit = sum(r["balance"] for r in rows if r["type"] == "income") - sum(
            r["balance"] for r in rows if r["type"] == "expense"
        )
        assets = [r for r in rows if r["type"] == "asset"]
        liabilities = [r for r in rows if r["type"] == "liability"]
        equity = [r for r in rows if r["type"] == "equity"]
        return Response({
            "assets": assets, "liabilities": liabilities, "equity": equity, "profit": profit,
            "totals": {
                "assets": sum(r["balance"] for r in assets),
                "liabilities_equity": sum(r["balance"] for r in liabilities + equity) + profit,
            },
        })


urlpatterns = build_urls(
    RESOURCES, extra=[path("reports/<str:kind>/", FinancialReportView.as_view(), name="financial-report")]
)
