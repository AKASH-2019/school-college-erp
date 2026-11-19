from decimal import Decimal

from django.db.models import Case, DecimalField, F, Q, Sum, Value, When
from django.db.models.functions import Coalesce
from rest_framework import serializers
from rest_framework.exceptions import ValidationError

from apps.core.resources import Resource, build_urls, make_serializer

from .models import Item, StockTransaction, Supplier

IM = "inventory-management."

ZERO = Value(Decimal("0"), output_field=DecimalField(max_digits=14, decimal_places=2))
posted = Q(transactions__status="posted")
stock_expr = Coalesce(
    Sum(
        Case(
            When(posted & Q(transactions__kind__in=StockTransaction.STOCK_IN), then=F("transactions__quantity")),
            When(posted & Q(transactions__kind__in=StockTransaction.STOCK_OUT), then=-F("transactions__quantity")),
            default=ZERO,
            output_field=DecimalField(max_digits=14, decimal_places=2),
        )
    ),
    ZERO,
)

_ItemBase = make_serializer(Item)


class ItemSerializer(_ItemBase):
    stock_on_hand = serializers.DecimalField(max_digits=14, decimal_places=2, read_only=True)

    class Meta(_ItemBase.Meta):
        pass


def post_txn(t, request):
    if t.status == "posted":
        raise ValidationError("Already posted.")
    if t.kind in ("requisition", "po"):
        raise ValidationError("Requisitions and purchase orders don't move stock; approve them instead.")
    if t.kind in StockTransaction.STOCK_OUT:
        on_hand = Item.objects.filter(pk=t.item_id).annotate(s=stock_expr).values_list("s", flat=True).first() or 0
        if t.quantity > on_hand:
            raise ValidationError(f"Not enough stock: {on_hand} on hand, {t.quantity} requested.")
    t.status = "posted"


def unpost_txn(t, request):
    if t.status != "posted":
        raise ValidationError("Only posted lines can be unposted.")
    t.status = "draft"


RESOURCES = [
    Resource(
        "suppliers",
        Supplier,
        menu=[IM + "supplier.supplier-entry", IM + "supplier.supplier-list"],
        search=["name", "contact_person", "phone", "email"],
        filters={"is_active": ["exact"]},
    ),
    Resource(
        "items",
        Item,
        menu=[IM + "item.item-entry", IM + "item.item-list", IM + "item.item-bulk-entry",
              IM + "inventory-dashboard", IM + "stock-register-report", IM + "product-wise-report"],
        search=["code", "name", "description"],
        filters={"category": ["exact"], "unit": ["exact"], "brand": ["exact"], "store": ["exact"], "is_active": ["exact"]},
        select=["category", "unit", "brand", "store", "rack"],
        queryset=Item.objects.annotate(stock_on_hand=stock_expr),
        serializer_class=ItemSerializer,
        ordering=["name"],
    ),
    Resource(
        "stock-transactions",
        StockTransaction,
        menu=[IM + c for c in (
            "requisition.requisition-entry", "requisition.requisition-list",
            "item-issue.issue-entry", "item-issue.issue-list", "item-issue.issue-stock-post", "item-issue.issue-stock-unpost",
            "purchase-order.po-entry", "purchase-order.po-list",
            "goods-receive.grr-entry", "goods-receive.grr-list", "goods-receive.grr-stock-post",
            "issue-return.return-entry", "issue-return.return-list",
            "item-sales.sales-entry", "item-sales.sales-list",
            "stock-adjustment.adjustment-entry", "stock-adjustment.adjustment-list", "stock-adjustment.post-adjustment",
            "stock-consumption", "cc-wise-stock-consumption", "consumption-details-report",
        )],
        search=["txn_no", "item__name", "item__code", "party", "reference", "remarks"],
        filters={
            "kind": ["exact", "in"], "status": ["exact"], "item": ["exact"], "supplier": ["exact"],
            "store": ["exact"], "cost_center": ["exact"], "store_department": ["exact"], "date": ["gte", "lte"],
        },
        select=["item", "store", "store_department", "cost_center", "supplier"],
        read_only=["status"],
        transitions={
            "approve": {"status": "approved"},
            "post": post_txn,
            "unpost": unpost_txn,
            "cancel": {"status": "cancelled"},
        },
    ),
]

urlpatterns = build_urls(RESOURCES)
