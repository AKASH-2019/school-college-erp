from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone

from apps.academics.models import AcademicSession, SchoolClass
from apps.core.models import LookupItem, TimeStampedModel
from apps.core.utils import next_number
from apps.students.models import Student


class Account(TimeStampedModel):
    """Chart of accounts. Group accounts hold children; only ledgers take postings."""

    class Type(models.TextChoices):
        ASSET = "asset", "Asset"
        LIABILITY = "liability", "Liability"
        EQUITY = "equity", "Owner's equity"
        INCOME = "income", "Income"
        EXPENSE = "expense", "Expense"

    code = models.CharField(max_length=20, unique=True)
    name = models.CharField(max_length=120)
    account_type = models.CharField(max_length=10, choices=Type.choices)
    parent = models.ForeignKey(
        "self", null=True, blank=True, on_delete=models.PROTECT, related_name="children",
        limit_choices_to={"is_group": True},
    )
    is_group = models.BooleanField(default=False, help_text="Groups organise ledgers and can't be used in vouchers.")
    is_cash_or_bank = models.BooleanField(default=False)
    opening_balance = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal("0"))
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["code"]

    def __str__(self):
        return f"{self.code} · {self.name}"

    def clean(self):
        if self.parent_id and self.parent_id == self.pk:
            raise ValidationError({"parent": "An account can't be its own parent."})


class Voucher(TimeStampedModel):
    class Type(models.TextChoices):
        CASH_PAYMENT = "cash_payment", "Cash payment"
        BANK_PAYMENT = "bank_payment", "Bank payment"
        CASH_RECEIVE = "cash_receive", "Cash receive"
        BANK_RECEIVE = "bank_receive", "Bank receive"
        JOURNAL = "journal", "Journal"
        CONTRA = "contra", "Contra"

    PREFIX = {
        "cash_payment": "CPV", "bank_payment": "BPV", "cash_receive": "CRV",
        "bank_receive": "BRV", "journal": "JV", "contra": "CV",
    }

    voucher_no = models.CharField(max_length=20, unique=True, editable=False)
    voucher_type = models.CharField(max_length=15, choices=Type.choices, db_index=True)
    date = models.DateField(default=timezone.localdate, db_index=True)
    debit_account = models.ForeignKey(Account, on_delete=models.PROTECT, related_name="debits")
    credit_account = models.ForeignKey(Account, on_delete=models.PROTECT, related_name="credits")
    amount = models.DecimalField(max_digits=14, decimal_places=2)
    reference = models.CharField(max_length=60, blank=True, help_text="Cheque no., invoice no., ...")
    paid_to_received_from = models.CharField(max_length=120, blank=True)
    narration = models.TextField(blank=True)
    is_posted = models.BooleanField(default=False, db_index=True)
    posted_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-date", "-id"]

    def __str__(self):
        return self.voucher_no

    def clean(self):
        errors = {}
        if self.debit_account_id and self.debit_account_id == self.credit_account_id:
            errors["credit_account"] = "Debit and credit accounts must be different."
        if self.amount is not None and self.amount <= 0:
            errors["amount"] = "Amount must be greater than zero."
        for f in ("debit_account", "credit_account"):
            acc_id = getattr(self, f"{f}_id")
            if acc_id and Account.objects.filter(pk=acc_id, is_group=True).exists():
                errors[f] = "Pick a ledger account, not a group."
        if self.pk and Voucher.objects.filter(pk=self.pk, is_posted=True).exists() and self.is_posted:
            errors["__all__"] = "Posted vouchers can't be edited. Unpost first."
        if errors:
            raise ValidationError(errors)

    def save(self, *args, **kwargs):
        if not self.voucher_no:
            self.voucher_no = next_number(Voucher, "voucher_no", self.PREFIX.get(self.voucher_type, "V"))
        super().save(*args, **kwargs)


class Budget(TimeStampedModel):
    session = models.ForeignKey(AcademicSession, on_delete=models.PROTECT, related_name="budgets")
    account = models.ForeignKey(Account, on_delete=models.PROTECT, related_name="budgets")
    amount = models.DecimalField(max_digits=14, decimal_places=2)
    remarks = models.CharField(max_length=255, blank=True)

    class Meta:
        ordering = ["session__start_date", "account__code"]
        constraints = [models.UniqueConstraint(fields=["session", "account"], name="unique_budget_line")]

    def __str__(self):
        return f"{self.session} {self.account}"


class FeeStructure(TimeStampedModel):
    class Frequency(models.TextChoices):
        MONTHLY = "monthly", "Monthly"
        TERM = "term", "Per term"
        ANNUAL = "annual", "Annual"
        ONE_TIME = "one_time", "One time"

    session = models.ForeignKey(AcademicSession, on_delete=models.PROTECT, related_name="fee_structures")
    school_class = models.ForeignKey(SchoolClass, on_delete=models.PROTECT, related_name="fee_structures")
    fee_head = models.ForeignKey(
        LookupItem, on_delete=models.PROTECT, related_name="+", limit_choices_to={"category": "fee_head"}
    )
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    frequency = models.CharField(max_length=10, choices=Frequency.choices, default=Frequency.MONTHLY)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["school_class__numeric_order", "fee_head__name"]
        constraints = [
            models.UniqueConstraint(fields=["session", "school_class", "fee_head"], name="unique_fee_structure")
        ]

    def __str__(self):
        return f"{self.school_class} {self.fee_head} {self.amount}"


class PaymentSchedule(TimeStampedModel):
    session = models.ForeignKey(AcademicSession, on_delete=models.PROTECT, related_name="payment_schedules")
    title = models.CharField(max_length=120)
    fee_head = models.ForeignKey(
        LookupItem, null=True, blank=True, on_delete=models.PROTECT, related_name="+",
        limit_choices_to={"category": "fee_head"},
    )
    due_date = models.DateField()
    late_fine = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal("0"))
    remarks = models.CharField(max_length=255, blank=True)

    class Meta:
        ordering = ["due_date"]

    def __str__(self):
        return self.title


class FeeCollection(TimeStampedModel):
    class Method(models.TextChoices):
        CASH = "cash", "Cash"
        BANK = "bank", "Bank"
        MOBILE = "mobile", "Mobile banking"
        CARD = "card", "Card"

    class Status(models.TextChoices):
        DUE = "due", "Due"
        PAID = "paid", "Paid"

    receipt_no = models.CharField(max_length=20, unique=True, editable=False)
    student = models.ForeignKey(Student, on_delete=models.PROTECT, related_name="fee_collections")
    fee_head = models.ForeignKey(
        LookupItem, on_delete=models.PROTECT, related_name="+", limit_choices_to={"category": "fee_head"}
    )
    month = models.DateField(help_text="Billing month")
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    discount = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0"))
    status = models.CharField(max_length=5, choices=Status.choices, default=Status.PAID, db_index=True)
    paid_on = models.DateField(null=True, blank=True)
    method = models.CharField(max_length=10, choices=Method.choices, default=Method.CASH)
    transaction_ref = models.CharField(max_length=60, blank=True)
    remarks = models.CharField(max_length=255, blank=True)

    class Meta:
        ordering = ["-month", "-id"]

    def __str__(self):
        return self.receipt_no

    def save(self, *args, **kwargs):
        if not self.receipt_no:
            self.receipt_no = next_number(FeeCollection, "receipt_no", "RCPT")
        if self.status == self.Status.PAID and not self.paid_on:
            self.paid_on = timezone.localdate()
        super().save(*args, **kwargs)
