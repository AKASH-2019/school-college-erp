from django.db import models
from django.utils import timezone

from apps.academics.models import AcademicSession, SchoolClass
from apps.core.models import TimeStampedModel
from apps.core.utils import next_number
from apps.hr.models import Gender


class Enquiry(TimeStampedModel):
    class Source(models.TextChoices):
        WALK_IN = "walk_in", "Walk-in"
        PHONE = "phone", "Phone"
        WEBSITE = "website", "Website"
        REFERRAL = "referral", "Referral"
        SOCIAL = "social", "Social media"

    class Status(models.TextChoices):
        NEW = "new", "New"
        CONTACTED = "contacted", "Contacted"
        VISITED = "visited", "Visited campus"
        APPLIED = "applied", "Applied"
        CLOSED = "closed", "Closed"

    enquiry_no = models.CharField(max_length=20, unique=True, editable=False)
    enquiry_date = models.DateField(default=timezone.localdate)
    student_name = models.CharField(max_length=120)
    guardian_name = models.CharField(max_length=120)
    phone = models.CharField(max_length=20)
    email = models.EmailField(blank=True)
    class_interested = models.ForeignKey(
        SchoolClass, null=True, blank=True, on_delete=models.SET_NULL, related_name="enquiries"
    )
    source = models.CharField(max_length=10, choices=Source.choices, default=Source.WALK_IN)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.NEW, db_index=True)
    follow_up_date = models.DateField(null=True, blank=True)
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ["-enquiry_date", "-id"]
        verbose_name_plural = "enquiries"

    def __str__(self):
        return f"{self.enquiry_no} {self.student_name}"

    def save(self, *args, **kwargs):
        if not self.enquiry_no:
            self.enquiry_no = next_number(Enquiry, "enquiry_no", "ENQ")
        super().save(*args, **kwargs)


class AdmissionApplication(TimeStampedModel):
    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        APPROVED = "approved", "Approved"
        REJECTED = "rejected", "Rejected"
        ADMITTED = "admitted", "Admitted"

    application_no = models.CharField(max_length=20, unique=True, editable=False)
    applied_on = models.DateField(default=timezone.localdate)
    student_name = models.CharField(max_length=120)
    gender = models.CharField(max_length=10, choices=Gender.choices)
    date_of_birth = models.DateField(null=True, blank=True)
    session = models.ForeignKey(AcademicSession, on_delete=models.PROTECT, related_name="applications")
    school_class = models.ForeignKey(SchoolClass, on_delete=models.PROTECT, related_name="applications")
    guardian_name = models.CharField(max_length=120)
    phone = models.CharField(max_length=20)
    email = models.EmailField(blank=True)
    address = models.TextField(blank=True)
    previous_school = models.CharField(max_length=150, blank=True)
    enquiry = models.ForeignKey(Enquiry, null=True, blank=True, on_delete=models.SET_NULL, related_name="applications")
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PENDING, db_index=True)
    remarks = models.TextField(blank=True)

    class Meta:
        ordering = ["-applied_on", "-id"]

    def __str__(self):
        return f"{self.application_no} {self.student_name}"

    def save(self, *args, **kwargs):
        if not self.application_no:
            self.application_no = next_number(AdmissionApplication, "application_no", "APP")
        super().save(*args, **kwargs)
