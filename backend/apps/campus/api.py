from datetime import date, timedelta

from django.db.models import Q
from django.urls import path
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.core.resources import Resource, build_urls
from apps.hr.models import Holiday

from .models import (
    Activity,
    ActivityEnrollment,
    CafeteriaItem,
    CafeteriaSale,
    ClassTeacher,
    CommentBank,
    EmailLog,
    Event,
    Exam,
    GradeBoundary,
    Incident,
    Mark,
    Meeting,
    TeacherSubject,
)

GB = "grade-book-report."
AM = "activity-management."
EN = "email-notification."


def advance_mark(to):
    order = ["draft", "checked", "approved", "final"]

    def fn(mark, request):
        if order.index(to) != order.index(mark.status) + 1:
            raise ValidationError(f"A '{mark.get_status_display()}' mark can't move to '{to}'.")
        mark.status = to

    return fn


RESOURCES = [
    Resource(
        "events",
        Event,
        menu=["school-calendar.create-event", "school-calendar.event-list", "school-calendar.calendar"],
        search=["title", "location", "description"],
        filters={"event_type": ["exact"], "audience": ["exact"], "school_class": ["exact"],
                 "start_date": ["gte", "lte"], "is_active": ["exact"]},
        select=["school_class"],
    ),
    Resource(
        "grade-boundaries",
        GradeBoundary,
        menu=["basic-settings.grade-boundary"],
        search=["grade", "remarks"],
    ),
    Resource(
        "exams",
        Exam,
        menu=["basic-settings.grade-book", "basic-settings.assessment-configuration", GB + "report-card-dashboard"],
        search=["name", "remarks"],
        filters={"session": ["exact"], "school_class": ["exact"], "term": ["exact"], "is_published": ["exact"],
                 "start_date": ["gte", "lte"]},
        select=["session", "school_class"],
        transitions={"publish": {"is_published": True}, "unpublish": {"is_published": False}},
    ),
    Resource(
        "marks",
        Mark,
        menu=[GB + c for c in (
            "grade-book-mark-entry", "evaluation-report-card", "report-card-approvalhok", "report-card-approvalhoa",
            "report-card-dashboard-new", "subject-comment-checking", "subject-comment-approval",
            "term-final-comment-entry", "term-final-comment-checking", "term-final-comment-approval",
        )] + ["basic-settings.subject-comment-setup-basic"],
        search=["student__first_name", "student__last_name", "student__admission_no", "subject__name"],
        filters={"exam": ["exact"], "student": ["exact"], "subject": ["exact"], "status": ["exact"],
                 "grade": ["exact"], "student__school_class": ["exact"], "student__section": ["exact"]},
        select=["exam", "student", "subject"],
        read_only=["status"],
        transitions={
            "check": advance_mark("checked"),
            "approve": advance_mark("approved"),
            "finalize": advance_mark("final"),
            "send_back": {"status": "draft"},
        },
    ),
    Resource(
        "comment-bank",
        CommentBank,
        menu=["basic-settings.comment-bank"],
        search=["text"],
        filters={"category": ["exact"], "is_active": ["exact"]},
        select=["category"],
    ),
    Resource(
        "class-teachers",
        ClassTeacher,
        menu=["basic-settings.class-teacher-assign", "basic-settings.class-subject-teacher-report"],
        search=["teacher__first_name", "teacher__last_name", "school_class__name"],
        filters={"session": ["exact"], "school_class": ["exact"], "teacher": ["exact"]},
        select=["session", "school_class", "section", "section__school_class", "teacher"],
    ),
    Resource(
        "teacher-subjects",
        TeacherSubject,
        menu=["basic-settings.teachers-subject-assign", "basic-settings.class-subject-teacher-report"],
        search=["teacher__first_name", "teacher__last_name", "subject__name"],
        filters={"session": ["exact"], "school_class": ["exact"], "teacher": ["exact"], "subject": ["exact"]},
        select=["session", "teacher", "subject", "school_class", "section", "section__school_class"],
    ),
    Resource(
        "activities",
        Activity,
        menu=[AM + "create-activity-event", AM + "activity-event-list"],
        search=["name", "location", "description"],
        filters={"category": ["exact"], "coordinator": ["exact"], "start_date": ["gte", "lte"],
                 "requires_consent": ["exact"]},
        select=["category", "coordinator"],
    ),
    Resource(
        "activity-enrollments",
        ActivityEnrollment,
        menu=[AM + c for c in (
            "event-enrollment", "send-consent-form", "participant-list", "activity-attendance",
            "attendance-reportactivity", "manual-consent", "activity-list-by-student", "student-didnt-enrolled",
        )],
        search=["student__first_name", "student__last_name", "student__admission_no", "activity__name"],
        filters={"activity": ["exact"], "student": ["exact"], "consent": ["exact"], "attended": ["exact", "isnull"],
                 "student__school_class": ["exact"]},
        select=["activity", "student"],
        transitions={
            "send_consent": {"consent": "sent"},
            "consent_given": {"consent": "given"},
            "consent_declined": {"consent": "declined"},
            "mark_present": {"attended": True},
            "mark_absent": {"attended": False},
        },
    ),
    Resource(
        "cafeteria-items",
        CafeteriaItem,
        menu=["cafeteria.cafeteria-item-setup"],
        search=["name"],
        filters={"category": ["exact"], "is_available": ["exact"]},
    ),
    Resource(
        "cafeteria-sales",
        CafeteriaSale,
        menu=["cafeteria.sales-and-orders", "cafeteria.cafeteria-report"],
        search=["item__name", "student__first_name", "student__admission_no", "employee__first_name"],
        filters={"item": ["exact"], "buyer_type": ["exact"], "payment": ["exact"], "date": ["exact", "gte", "lte"]},
        select=["item", "student", "employee"],
    ),
    Resource(
        "incidents",
        Incident,
        menu=["incident-management.incident-entry", "incident-management.incident-list"],
        search=["title", "description", "student__first_name", "student__admission_no", "location"],
        filters={"incident_type": ["exact"], "severity": ["exact"], "status": ["exact"], "student": ["exact"],
                 "date": ["gte", "lte"], "parent_informed": ["exact"]},
        select=["student", "reported_by"],
        transitions={"resolve": {"status": "resolved"}, "reopen": {"status": "open"}},
    ),
    Resource(
        "meetings",
        Meeting,
        menu=["meeting-register.parent-meeting-approval", "meeting-register.create-internal-meeting",
              "meeting-register.todays-meeting-schedule"],
        search=["title", "requested_by", "participants", "agenda", "student__first_name"],
        filters={"meeting_type": ["exact"], "status": ["exact"], "date": ["exact", "gte", "lte"],
                 "host": ["exact"], "student": ["exact"]},
        select=["student", "host"],
        transitions={
            "approve": {"status": "approved"},
            "reject": {"status": "rejected"},
            "complete": {"status": "completed"},
        },
    ),
    Resource(
        "email-logs",
        EmailLog,
        menu=[EN + c for c in (
            "payment-received-email", "payment-due-email", "staff-email-compose", "student-email-compose",
            "email-log", "activity-email-compose", "transport-email-compose",
        )] + ["student-attendance.manual-attendance-email-noti"],
        search=["subject", "recipients", "body"],
        filters={"category": ["exact"], "status": ["exact"], "school_class": ["exact"]},
        select=["school_class"],
        read_only=["status", "sent_at"],
        transitions={"mark_sent": {"status": "sent", "sent_at": "__now__"}},
    ),
]


class CalendarFeedView(APIView):
    """
    Academic calendar for any signed-in user.
    GET /api/campus/calendar/?start=2026-11-01&end=2026-11-30
    Merges school events, exams, holidays (and, for staff, meetings and activities)
    into one list: {id, kind, type, title, start, end, time, location, meta}.
    """

    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            start = date.fromisoformat(request.query_params.get("start", ""))
            end = date.fromisoformat(request.query_params.get("end", ""))
        except ValueError:
            today = date.today()
            start = today.replace(day=1)
            end = (start + timedelta(days=40)).replace(day=1) - timedelta(days=1)
        if (end - start).days > 400:
            raise ValidationError("Range too long (max ~13 months).")

        user = request.user
        is_staff = user.user_type == "staff"
        overlap = Q(start_date__lte=end, end_date__gte=start)
        items = []

        ev = Event.objects.filter(overlap, is_active=True).select_related("school_class")
        if not is_staff:
            ev = ev.exclude(audience="staff")
        for e in ev:
            items.append({
                "id": f"event-{e.id}", "kind": "event", "type": e.event_type, "title": e.title,
                "start": e.start_date, "end": e.end_date,
                "time": e.start_time.strftime("%H:%M") if e.start_time else None,
                "location": e.location, "meta": e.school_class.name if e.school_class_id else "All classes",
                "description": e.description,
            })

        for x in Exam.objects.filter(overlap).select_related("school_class", "session"):
            items.append({
                "id": f"exam-{x.id}", "kind": "exam", "type": "exam", "title": x.name,
                "start": x.start_date, "end": x.end_date, "time": None, "location": "",
                "meta": x.school_class.name if x.school_class_id else "All classes",
                "description": x.get_term_display(),
            })
            if x.result_date and start <= x.result_date <= end:
                items.append({
                    "id": f"result-{x.id}", "kind": "exam", "type": "deadline", "title": f"Result: {x.name}",
                    "start": x.result_date, "end": x.result_date, "time": None, "location": "",
                    "meta": x.school_class.name if x.school_class_id else "All classes", "description": "",
                })

        for h in Holiday.objects.filter(overlap, employee__isnull=True):
            items.append({
                "id": f"holiday-{h.id}", "kind": "holiday", "type": "holiday", "title": h.title,
                "start": h.start_date, "end": h.end_date, "time": None, "location": "",
                "meta": h.get_holiday_type_display(), "description": h.description,
            })

        if is_staff:
            for a in Activity.objects.filter(overlap).select_related("category"):
                items.append({
                    "id": f"activity-{a.id}", "kind": "activity", "type": "activity", "title": a.name,
                    "start": a.start_date, "end": a.end_date, "time": None, "location": a.location,
                    "meta": a.category.name, "description": a.description,
                })
            for m in Meeting.objects.filter(date__gte=start, date__lte=end).exclude(status="rejected"):
                items.append({
                    "id": f"meeting-{m.id}", "kind": "meeting", "type": "meeting", "title": m.title,
                    "start": m.date, "end": m.date, "time": m.start_time.strftime("%H:%M"),
                    "location": m.location, "meta": m.get_meeting_type_display(), "description": m.agenda,
                })

        items.sort(key=lambda i: (i["start"], i["time"] or ""))
        return Response({"start": start, "end": end, "items": items})


urlpatterns = build_urls(RESOURCES, extra=[path("calendar/", CalendarFeedView.as_view(), name="calendar-feed")])
