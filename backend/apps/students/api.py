import django_filters
from django.db.models import Count, Q

from apps.core.resources import Resource, build_urls

from .models import (
    DownloadForm,
    PickupPerson,
    Student,
    StudentAttendance,
    StudentDocument,
    StudentLeave,
    StudentSubject,
    Worksheet,
)

SM = "student-management."
SA = "student-attendance."


class StudentFilter(django_filters.FilterSet):
    foreign = django_filters.BooleanFilter(method="filter_foreign", label="Foreign students")
    has_siblings = django_filters.BooleanFilter(method="filter_siblings", label="Has siblings")
    has_transport = django_filters.BooleanFilter(method="filter_transport", label="Uses transport")

    class Meta:
        model = Student
        fields = {
            "session": ["exact"],
            "school_class": ["exact"],
            "section": ["exact"],
            "shift": ["exact"],
            "gender": ["exact"],
            "religion": ["exact"],
            "status": ["exact"],
            "father_profession": ["exact", "icontains"],
            "sibling_group": ["exact"],
            "admission_date": ["gte", "lte"],
        }

    def filter_foreign(self, qs, name, value):
        cond = ~Q(nationality__iexact="Bangladeshi") & ~Q(nationality="")
        return qs.filter(cond) if value else qs.exclude(cond)

    def filter_siblings(self, qs, name, value):
        groups = (
            Student.objects.exclude(sibling_group="")
            .values("sibling_group")
            .annotate(n=Count("id"))
            .filter(n__gt=1)
            .values("sibling_group")
        )
        return qs.filter(sibling_group__in=groups) if value else qs.exclude(sibling_group__in=groups)

    def filter_transport(self, qs, name, value):
        return qs.exclude(transport_route="") if value else qs.filter(transport_route="")


RESOURCES = [
    Resource(
        "students",
        Student,
        menu=[SM + c for c in (
            "student-list", "student-details", "student-edit", "add-archive-student", "archived-student-list",
            "promote-student", "add-student-repeat", "session-summary", "historical-data", "deleted-students",
            "sibling-assign", "vehicle-info-update", "generate-roll-no", "profession-report", "gender-report",
            "foreign-student-report", "sibling-report",
        )],
        search=["admission_no", "roll_no", "first_name", "last_name", "father_name", "guardian_phone", "father_phone"],
        filterset_class=StudentFilter,
        select=["session", "school_class", "section", "shift", "user", "parent_user"],
        transitions={
            "archive": {"status": "archived"},
            "restore": {"status": "active"},
            "soft_delete": {"status": "deleted"},
        },
    ),
    Resource(
        "student-subjects",
        StudentSubject,
        menu=["basic-settings.students-subject-assign", SM + "students-subject-report"],
        search=["student__first_name", "student__admission_no", "subject__name"],
        filters={"student": ["exact"], "subject": ["exact"], "session": ["exact"],
                 "student__school_class": ["exact"], "is_optional": ["exact"]},
        select=["student", "subject", "session"],
    ),
    Resource(
        "student-documents",
        StudentDocument,
        menu=[SM + "parent-document"],
        search=["title", "reference_no", "student__first_name", "student__admission_no"],
        filters={"student": ["exact"], "doc_type": ["exact"]},
        select=["student"],
    ),
    Resource(
        "pickup-people",
        PickupPerson,
        menu=[SM + "pickup-card", SM + "pickup-id-card-print"],
        search=["name", "phone", "card_no", "student__first_name", "student__admission_no"],
        filters={"student": ["exact"], "is_active": ["exact"]},
        select=["student"],
    ),
    Resource(
        "worksheets",
        Worksheet,
        menu=[SM + "create-worksheet", SM + "worksheet-list"],
        search=["title", "description"],
        filters={"school_class": ["exact"], "section": ["exact"], "subject": ["exact"], "teacher": ["exact"],
                 "assigned_on": ["gte", "lte"]},
        select=["school_class", "section", "subject", "teacher"],
    ),
    Resource(
        "download-forms",
        DownloadForm,
        menu=[SM + "form-download-list"],
        search=["title", "category", "description"],
        filters={"category": ["exact"], "is_active": ["exact"]},
    ),
    Resource(
        "student-attendance",
        StudentAttendance,
        menu=[SA + c for c in (
            "daily-student-attendance", "manual-attendance", "attendance-dashboard", "student-time-card",
            "students-monthly-report", "late-notification", "absent-sms", "attendance-summary-report",
        )],
        search=["student__first_name", "student__last_name", "student__admission_no"],
        filters={"student": ["exact"], "status": ["exact"], "date": ["exact", "gte", "lte"],
                 "student__school_class": ["exact"], "student__section": ["exact"]},
        select=["student", "student__school_class", "student__section"],
    ),
    Resource(
        "student-leaves",
        StudentLeave,
        menu=[SA + "student-leave-list", SA + "student-leave-approval"],
        search=["student__first_name", "student__admission_no", "reason"],
        filters={"student": ["exact"], "status": ["exact"], "start_date": ["gte", "lte"],
                 "student__school_class": ["exact"]},
        select=["student"],
        transitions={"approve": {"status": "approved"}, "reject": {"status": "rejected"}},
    ),
]

urlpatterns = build_urls(RESOURCES)
