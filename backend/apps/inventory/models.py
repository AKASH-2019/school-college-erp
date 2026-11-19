from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone

from apps.core.models import LookupItem, TimeStampedModel
from apps.core.utils import next_number


def lk(category, **kw):
    return models.ForeignKey(
        LookupItem, on_delete=models.PROTECT, limit_choices_to={"category": category}, related_name="+", **kw
    )


class Supplier(TimeStampedModel):
    name = models.CharField(max_length=150, unique=True)
    contact_person = models.CharField(max_length=100, blank=True)
    phone = models.CharField(max_length=20, blank=True)
    email = models.EmailField(blank=True)
    address = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class Item(TimeStampedModel):
    code = models.CharField(max_length=30, unique=True)
    name = models.CharField(max_length=150)
    category = lk("item_category")
    unit = lk("unit")
    brand = lk("brand", null=True, blank=True)
    store = lk("store", null=True, blank=True)
    rack = lk("store_rack", null=True, blank=True)
    unit_price = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0"))
    reorder_level = models.PositiveIntegerField(default=0)
    description = models.CharField(max_length=255, blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return f"{self.name} ({self.code})"


class StockTransaction(TimeStampedModel):
    """
    One line per movement. Kinds that change stock once posted:
      in  : grr (goods receive), return (issue return), adjustment (+/- qty)
      out : issue, sale
    Requisitions and purchase orders are documents only and never move stock.
    """

    class Kind(models.TextChoices):
        REQUISITION = "requisition", "Requisition"
        PURCHASE_ORDER = "po", "Purchase order"
        GOODS_RECEIVE = "grr", "Goods receive"
        ISSUE = "issue", "Item issue"
        RETURN = "return", "Issue return"
        SALE = "sale", "Item sale"
        ADJUSTMENT = "adjustment", "Stock adjustment"

    class Status(models.TextChoices):
        DRAFT = "draft", "Draft"
        APPROVED = "approved", "Approved"
        POSTED = "posted", "Posted"
        CANCELLED = "cancelled", "Cancelled"

    PREFIX = {"requisition": "REQ", "po": "PO", "grr": "GRR", "issue": "ISS", "return": "RET",
              "sale": "SAL", "adjustment": "ADJ"}
    STOCK_IN = ("grr", "return", "adjustment")
    STOCK_OUT = ("issue", "sale")

    txn_no = models.CharField(max_length=20, unique=True, editable=False)
    kind = models.CharField(max_length=12, choices=Kind.choices, db_index=True)
    date = models.DateField(default=timezone.localdate, db_index=True)
    item = models.ForeignKey(Item, on_delete=models.PROTECT, related_name="transactions")
    quantity = models.DecimalField(max_digits=12, decimal_places=2, help_text="Use a negative number to reduce stock in an adjustment.")
    rate = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0"))
    amount = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal("0"), editable=False)
    store = lk("store", null=True, blank=True)
    store_department = lk("store_department", null=True, blank=True)
    cost_center = lk("cost_center", null=True, blank=True)
    supplier = models.ForeignKey(Supplier, null=True, blank=True, on_delete=models.PROTECT, related_name="transactions")
    party = models.CharField(max_length=120, blank=True, help_text="Issued to / sold to / requested by")
    reference = models.CharField(max_length=60, blank=True)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.DRAFT, db_index=True)
    remarks = models.CharField(max_length=255, blank=True)

    class Meta:
        ordering = ["-date", "-id"]

    def __str__(self):
        return self.txn_no

    def clean(self):
        if self.quantity is not None and self.kind != "adjustment" and self.quantity <= 0:
            raise ValidationError({"quantity": "Quantity must be greater than zero."})
        if self.kind in ("grr", "po") and not self.supplier_id:
            raise ValidationError({"supplier": "Supplier is required."})

    def save(self, *args, **kwargs):
        if not self.txn_no:
            self.txn_no = next_number(StockTransaction, "txn_no", self.PREFIX.get(self.kind, "TX"))
        self.amount = (self.quantity or 0) * (self.rate or 0)
        super().save(*args, **kwargs)

    @property
    def signed_quantity(self):
        if self.kind in self.STOCK_OUT:
            return -self.quantity
        if self.kind in self.STOCK_IN:
            return self.quantity
        return Decimal("0")
