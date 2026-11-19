from django.db.models import Count, ProtectedError
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import Role
from apps.core.permissions import IsStaffUser
from apps.core.viewsets import ERPModelViewSet

from .models import AcademicSession, SchoolClass, Section, Subject, SubjectType
from .serializers import (
    AcademicSessionSerializer,
    SchoolClassSerializer,
    SectionSerializer,
    SubjectSerializer,
    SubjectTypeSerializer,
)


class ProtectedDeleteMixin:
    def perform_destroy(self, instance):
        try:
            instance.delete()
        except ProtectedError:
            raise ValidationError(
                f"'{instance}' is used by other records and can't be deleted. Mark it inactive instead."
            )


class AcademicSessionViewSet(ProtectedDeleteMixin, ERPModelViewSet):
    menu_code = "basic-settings.session-list"
    queryset = AcademicSession.objects.all()
    serializer_class = AcademicSessionSerializer
    search_fields = ["name"]
    filterset_fields = ["is_current", "is_active"]
    ordering_fields = ["start_date", "name"]


class SchoolClassViewSet(ProtectedDeleteMixin, ERPModelViewSet):
    menu_code = "basic-settings.class-list"
    queryset = SchoolClass.objects.annotate(section_count=Count("sections")).order_by("numeric_order", "name")
    serializer_class = SchoolClassSerializer
    search_fields = ["name", "code"]
    filterset_fields = ["is_active"]
    ordering_fields = ["numeric_order", "name"]


class SectionViewSet(ProtectedDeleteMixin, ERPModelViewSet):
    menu_code = "basic-settings.section-list"
    queryset = Section.objects.select_related("school_class")
    serializer_class = SectionSerializer
    search_fields = ["name", "school_class__name", "room_no"]
    filterset_fields = ["school_class", "is_active"]
    ordering_fields = ["school_class__numeric_order", "name"]


class SubjectTypeViewSet(ProtectedDeleteMixin, ERPModelViewSet):
    menu_code = "basic-settings.subject-type"
    queryset = SubjectType.objects.all()
    serializer_class = SubjectTypeSerializer
    search_fields = ["name"]
    filterset_fields = ["is_active"]


class SubjectViewSet(ProtectedDeleteMixin, ERPModelViewSet):
    menu_code = "basic-settings.subject"
    queryset = Subject.objects.select_related("subject_type").prefetch_related("classes")
    serializer_class = SubjectSerializer
    search_fields = ["name", "code"]
    filterset_fields = ["subject_type", "classes", "is_active"]
    ordering_fields = ["name", "code"]


class LookupView(APIView):
    """
    Lightweight dropdown data for any staff screen, so a form (e.g. Subject)
    can list classes even if the role can't open the Class List screen.
    GET /api/academics/lookups/?include=classes,sections,sessions,subject_types,subjects
    """

    permission_classes = [IsStaffUser]

    SOURCES = {
        "sessions": lambda: AcademicSession.objects.filter(is_active=True).values("id", "name", "is_current"),
        "classes": lambda: SchoolClass.objects.filter(is_active=True).values("id", "name", "code"),
        "sections": lambda: Section.objects.filter(is_active=True).values("id", "name", "school_class_id"),
        "subject_types": lambda: SubjectType.objects.filter(is_active=True).values("id", "name"),
        "subjects": lambda: Subject.objects.filter(is_active=True).values("id", "name", "code"),
        "roles": lambda: Role.objects.filter(is_active=True).values("id", "name", "code"),
    }

    def get(self, request):
        wanted = request.query_params.get("include")
        keys = [k.strip() for k in wanted.split(",")] if wanted else list(self.SOURCES)
        return Response({k: list(self.SOURCES[k]()) for k in keys if k in self.SOURCES})
