from apps.core.resources import Resource, build_urls

from .models import AdmissionApplication, Enquiry

AM = "admission-management."

RESOURCES = [
    Resource(
        "enquiries",
        Enquiry,
        menu=[AM + "enquiry-list", AM + "enquiry-dashboard"],
        search=["enquiry_no", "student_name", "guardian_name", "phone", "email"],
        filters={"status": ["exact"], "source": ["exact"], "class_interested": ["exact"],
                 "enquiry_date": ["gte", "lte"]},
        select=["class_interested"],
    ),
    Resource(
        "applications",
        AdmissionApplication,
        menu=[AM + "admission-applied-list"],
        search=["application_no", "student_name", "guardian_name", "phone"],
        filters={"status": ["exact"], "session": ["exact"], "school_class": ["exact"], "applied_on": ["gte", "lte"]},
        select=["session", "school_class", "enquiry"],
        transitions={
            "approve": {"status": "approved"},
            "reject": {"status": "rejected"},
            "mark_admitted": {"status": "admitted"},
        },
    ),
]

urlpatterns = build_urls(RESOURCES)
