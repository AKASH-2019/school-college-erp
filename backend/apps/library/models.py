from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone

from apps.core.models import LookupItem, TimeStampedModel
from apps.hr.models import Employee
from apps.students.models import Student

FINE_PER_DAY = Decimal("5")


class Book(TimeStampedModel):
    accession_no = models.CharField(max_length=30, unique=True)
    title = models.CharField(max_length=200)
    author = models.CharField(max_length=150, blank=True)
    isbn = models.CharField(max_length=20, blank=True)
    category = models.ForeignKey(
        LookupItem, null=True, blank=True, on_delete=models.PROTECT, related_name="+",
        limit_choices_to={"category": "book_category"},
    )
    publisher = models.CharField(max_length=120, blank=True)
    edition = models.CharField(max_length=30, blank=True)
    rack = models.CharField(max_length=30, blank=True)
    copies = models.PositiveIntegerField(default=1)
    price = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal("0"))
    received_on = models.DateField(default=timezone.localdate)
    source = models.CharField(max_length=60, blank=True, help_text="Purchase, donation, ...")
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["title"]

    def __str__(self):
        return f"{self.title} [{self.accession_no}]"


class BookIssue(TimeStampedModel):
    class Borrower(models.TextChoices):
        STUDENT = "student", "Student"
        STAFF = "staff", "Staff"

    class Status(models.TextChoices):
        ISSUED = "issued", "Issued"
        RETURNED = "returned", "Returned"
        LOST = "lost", "Lost"

    book = models.ForeignKey(Book, on_delete=models.PROTECT, related_name="issues")
    borrower_type = models.CharField(max_length=10, choices=Borrower.choices, default=Borrower.STUDENT)
    student = models.ForeignKey(Student, null=True, blank=True, on_delete=models.PROTECT, related_name="book_issues")
    employee = models.ForeignKey(Employee, null=True, blank=True, on_delete=models.PROTECT, related_name="book_issues")
    issue_date = models.DateField(default=timezone.localdate)
    due_date = models.DateField()
    return_date = models.DateField(null=True, blank=True)
    fine = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal("0"))
    fine_paid = models.BooleanField(default=False)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.ISSUED, db_index=True)
    remarks = models.CharField(max_length=255, blank=True)

    class Meta:
        ordering = ["-issue_date", "-id"]

    def __str__(self):
        return f"{self.book} → {self.borrower_name}"

    @property
    def borrower_name(self):
        return str(self.student or self.employee or "")

    def clean(self):
        if self.borrower_type == "student" and not self.student_id:
            raise ValidationError({"student": "Choose the student."})
        if self.borrower_type == "staff" and not self.employee_id:
            raise ValidationError({"employee": "Choose the staff member."})
        if self.due_date and self.issue_date and self.due_date < self.issue_date:
            raise ValidationError({"due_date": "Due date can't be before the issue date."})
        if not self.pk and self.book_id:
            out = BookIssue.objects.filter(book_id=self.book_id, status="issued").count()
            copies = Book.objects.filter(pk=self.book_id).values_list("copies", flat=True).first() or 0
            if out >= copies:
                raise ValidationError({"book": "All copies of this book are issued."})
