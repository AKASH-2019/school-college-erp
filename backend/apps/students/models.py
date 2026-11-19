from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models

from apps.academics.models import AcademicSession, SchoolClass, Section, Subject
from apps.core.models import TimeStampedModel
from apps.hr.models import Employee, Gender, Shift


class Student(TimeStampedModel):
    class Status(models.TextChoices):
        ACTIVE = "active", "Active"
        ARCHIVED = "archived", "Archived"
        PASSED_OUT = "passed_out", "Passed out"
        DELETED = "deleted", "Deleted"

    admission_no = models.CharField(max_length=20, unique=True)
    roll_no = models.CharField(max_length=10, blank=True)
    first_name = models.CharField(max_length=60)
    last_name = models.CharField(max_length=60, blank=True)
    gender = models.CharField(max_length=10, choices=Gender.choices)
    date_of_birth = models.DateField(null=True, blank=True)
    blood_group = models.CharField(max_length=5, blank=True)
    religion = models.CharField(max_length=30, blank=True)
    nationality = models.CharField(max_length=40, default="Bangladeshi")
    session = models.ForeignKey(AcademicSession, on_delete=models.PROTECT, related_name="students")
    school_class = models.ForeignKey(SchoolClass, on_delete=models.PROTECT, related_name="students")
    section = models.ForeignKey(Section, null=True, blank=True, on_delete=models.SET_NULL, related_name="students")
    shift = models.ForeignKey(
        Shift, null=True, blank=True, on_delete=models.SET_NULL, related_name="students",
        limit_choices_to={"kind": "class"},
    )
    admission_date = models.DateField(null=True, blank=True)
    previous_school = models.CharField(max_length=150, blank=True)

    father_name = models.CharField(max_length=100, blank=True)
    father_profession = models.CharField(max_length=60, blank=True)
    father_phone = models.CharField(max_length=20, blank=True)
    mother_name = models.CharField(max_length=100, blank=True)
    mother_profession = models.CharField(max_length=60, blank=True)
    mother_phone = models.CharField(max_length=20, blank=True)
    guardian_name = models.CharField(max_length=100, blank=True)
    guardian_relation = models.CharField(max_length=30, blank=True)
    guardian_phone = models.CharField(max_length=20, blank=True)
    guardian_email = models.EmailField(blank=True)
    present_address = models.TextField(blank=True)
    permanent_address = models.TextField(blank=True)

    transport_route = models.CharField(max_length=80, blank=True)
    vehicle_no = models.CharField(max_length=30, blank=True)
    pickup_point = models.CharField(max_length=100, blank=True)

    sibling_group = models.CharField(
        max_length=30, blank=True, db_index=True,
        help_text="Same code for brothers and sisters, e.g. the elder sibling's admission no.",
    )
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.ACTIVE, db_index=True)
    remarks = models.TextField(blank=True)

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="student_profile",
        limit_choices_to={"user_type": "student"},
    )
    parent_user = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="children",
        limit_choices_to={"user_type": "parent"},
    )

    class Meta:
        ordering = ["school_class__numeric_order", "section__name", "roll_no", "first_name"]

    def __str__(self):
        return f"{self.first_name} {self.last_name}".strip() + f" ({self.admission_no})"

    def clean(self):
        if self.section_id and self.school_class_id and self.section.school_class_id != self.school_class_id:
            raise ValidationError({"section": "This section belongs to a different class."})


class StudentSubject(TimeStampedModel):
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name="subjects")
    subject = models.ForeignKey(Subject, on_delete=models.PROTECT, related_name="student_assignments")
    session = models.ForeignKey(AcademicSession, on_delete=models.PROTECT, related_name="+")
    is_optional = models.BooleanField(default=False)

    class Meta:
        ordering = ["student__admission_no", "subject__name"]
        constraints = [
            models.UniqueConstraint(fields=["student", "subject", "session"], name="unique_student_subject")
        ]

    def __str__(self):
        return f"{self.student} - {self.subject}"


class StudentDocument(TimeStampedModel):
    class DocType(models.TextChoices):
        BIRTH_CERTIFICATE = "birth_certificate", "Birth certificate"
        PARENT_NID = "parent_nid", "Parent ID"
        TRANSFER_CERTIFICATE = "transfer_certificate", "Transfer certificate"
        MEDICAL = "medical", "Medical record"
        OTHER = "other", "Other"

    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name="documents")
    doc_type = models.CharField(max_length=25, choices=DocType.choices)
    title = models.CharField(max_length=120)
    reference_no = models.CharField(max_length=60, blank=True)
    received_on = models.DateField(null=True, blank=True)
    file = models.FileField(upload_to="student-docs/", null=True, blank=True)
    remarks = models.CharField(max_length=255, blank=True)

    class Meta:
        ordering = ["-received_on"]

    def __str__(self):
        return self.title


class PickupPerson(TimeStampedModel):
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name="pickup_people")
    name = models.CharField(max_length=100)
    relation = models.CharField(max_length=30)
    phone = models.CharField(max_length=20)
    card_no = models.CharField(max_length=30, blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["student__admission_no", "name"]

    def __str__(self):
        return f"{self.name} ({self.relation})"


class Worksheet(TimeStampedModel):
    title = models.CharField(max_length=150)
    school_class = models.ForeignKey(SchoolClass, on_delete=models.PROTECT, related_name="worksheets")
    section = models.ForeignKey(Section, null=True, blank=True, on_delete=models.SET_NULL, related_name="worksheets")
    subject = models.ForeignKey(Subject, on_delete=models.PROTECT, related_name="worksheets")
    teacher = models.ForeignKey(Employee, null=True, blank=True, on_delete=models.SET_NULL, related_name="worksheets")
    assigned_on = models.DateField()
    due_date = models.DateField(null=True, blank=True)
    description = models.TextField(blank=True)

    class Meta:
        ordering = ["-assigned_on"]

    def __str__(self):
        return self.title

    def clean(self):
        if self.due_date and self.assigned_on and self.due_date < self.assigned_on:
            raise ValidationError({"due_date": "Due date can't be before the assigned date."})


class DownloadForm(TimeStampedModel):
    title = models.CharField(max_length=150)
    category = models.CharField(max_length=60, blank=True)
    link = models.URLField(blank=True)
    file = models.FileField(upload_to="forms/", null=True, blank=True)
    description = models.CharField(max_length=255, blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["title"]

    def __str__(self):
        return self.title


class StudentAttendance(TimeStampedModel):
    class Status(models.TextChoices):
        PRESENT = "present", "Present"
        LATE = "late", "Late"
        ABSENT = "absent", "Absent"
        LEAVE = "leave", "On leave"

    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name="attendance")
    date = models.DateField(db_index=True)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PRESENT, db_index=True)
    in_time = models.TimeField(null=True, blank=True)
    out_time = models.TimeField(null=True, blank=True)
    remarks = models.CharField(max_length=255, blank=True)

    class Meta:
        ordering = ["-date", "student__school_class__numeric_order", "student__roll_no"]
        constraints = [models.UniqueConstraint(fields=["student", "date"], name="unique_student_attendance_day")]

    def __str__(self):
        return f"{self.student} {self.date}"


class StudentLeave(TimeStampedModel):
    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        APPROVED = "approved", "Approved"
        REJECTED = "rejected", "Rejected"

    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name="leaves")
    start_date = models.DateField()
    end_date = models.DateField()
    reason = models.TextField()
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PENDING, db_index=True)
    remarks = models.CharField(max_length=255, blank=True)

    class Meta:
        ordering = ["-start_date"]

    def __str__(self):
        return f"{self.student} {self.start_date}"

    def clean(self):
        if self.start_date and self.end_date and self.end_date < self.start_date:
            raise ValidationError({"end_date": "End date can't be before the start date."})
