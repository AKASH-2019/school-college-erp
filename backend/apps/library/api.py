import django_filters
from django.db.models import Count, F, Q
from django.utils import timezone
from rest_framework import serializers
from rest_framework.exceptions import ValidationError

from apps.core.resources import Resource, build_urls, make_serializer

from .models import FINE_PER_DAY, Book, BookIssue

LM = "library-management."

_BookBase = make_serializer(Book)


class BookSerializer(_BookBase):
    issued = serializers.IntegerField(read_only=True)
    available = serializers.IntegerField(read_only=True)

    class Meta(_BookBase.Meta):
        pass


def return_book(issue, request):
    if issue.status != "issued":
        raise ValidationError("This book isn't currently issued.")
    today = timezone.localdate()
    issue.return_date = today
    issue.status = "returned"
    late = (today - issue.due_date).days
    if late > 0 and not issue.fine:
        issue.fine = FINE_PER_DAY * late


class IssueFilter(django_filters.FilterSet):
    overdue = django_filters.BooleanFilter(method="filter_overdue", label="Overdue")
    has_fine = django_filters.BooleanFilter(method="filter_fine", label="Has fine")

    class Meta:
        model = BookIssue
        fields = {
            "book": ["exact"], "borrower_type": ["exact"], "student": ["exact"], "employee": ["exact"],
            "status": ["exact"], "fine_paid": ["exact"], "issue_date": ["gte", "lte"],
        }

    def filter_overdue(self, qs, name, value):
        cond = Q(status="issued", due_date__lt=timezone.localdate())
        return qs.filter(cond) if value else qs.exclude(cond)

    def filter_fine(self, qs, name, value):
        return qs.filter(fine__gt=0) if value else qs.filter(fine=0)


RESOURCES = [
    Resource(
        "books",
        Book,
        menu=[LM + c for c in ("book", "register", "book-receive", "barcode-print", "books-stock-report", "library-dashboard")],
        search=["accession_no", "title", "author", "isbn", "publisher"],
        filters={"category": ["exact"], "is_active": ["exact"], "received_on": ["gte", "lte"]},
        select=["category"],
        queryset=Book.objects.annotate(issued=Count("issues", filter=Q(issues__status="issued"))).annotate(
            available=F("copies") - F("issued")
        ),
        serializer_class=BookSerializer,
        ordering=["title"],
    ),
    Resource(
        "book-issues",
        BookIssue,
        menu=[LM + c for c in (
            "book-issue", "book-issue-list", "book-return", "pending-books-report", "book-ledger-report",
            "staff-student-ledger-report", "fine-charged-report", "fine-collection-entry", "fine-collection-report",
        )],
        search=["book__title", "book__accession_no", "student__first_name", "student__admission_no",
                "employee__first_name", "employee__employee_id"],
        filterset_class=IssueFilter,
        select=["book", "student", "employee"],
        transitions={
            "return_book": return_book,
            "collect_fine": {"fine_paid": True},
            "mark_lost": {"status": "lost"},
        },
    ),
]

urlpatterns = build_urls(RESOURCES)
