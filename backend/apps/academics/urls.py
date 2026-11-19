from django.urls import path
from rest_framework.routers import DefaultRouter

from .views import (
    AcademicSessionViewSet,
    LookupView,
    SchoolClassViewSet,
    SectionViewSet,
    SubjectTypeViewSet,
    SubjectViewSet,
)

router = DefaultRouter()
router.register("sessions", AcademicSessionViewSet, basename="session")
router.register("classes", SchoolClassViewSet, basename="class")
router.register("sections", SectionViewSet, basename="section")
router.register("subject-types", SubjectTypeViewSet, basename="subject-type")
router.register("subjects", SubjectViewSet, basename="subject")

urlpatterns = [path("lookups/", LookupView.as_view(), name="lookups")] + router.urls
