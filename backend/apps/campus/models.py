from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone

from apps.academics.models import AcademicSession, SchoolClass, Section, Subject
from apps.core.models import LookupItem, TimeStampedModel
from apps.hr.models import Employee
from apps.students.models import Student


def _dates_ok(obj, start="start_date", end="end_date"):
    s, e = getattr(obj, start), getattr(obj, end)
    if s and e and e < s:
        raise ValidationError({end: "End date can't be before the start date."})


# ---------------------------------------------------------------- calendar
class Event(TimeStampedModel):
    class Type(models.TextChoices):
        EVENT = "event", "School event"
        EXAM = "exam", "Exam"
        HOLIDAY = "holiday", "Holiday"
        MEETING = "meeting", "Meeting / PTM"
        SPORTS = "sports", "Sports"
        CULTURAL = "cultural", "Cultural"
        DEADLINE = "deadline", "Deadline"
        OTHER = "other", "Other"

    class Audience(models.TextChoices):
        ALL = "all", "Everyone"
        STAFF = "staff", "Staff only"
        STUDENTS = "students", "Students & parents"

    title = models.CharField(max_length=150)
    event_type = models.CharField(max_length=10, choices=Type.choices, default=Type.EVENT, db_index=True)
    start_date = models.DateField(db_index=True)
    end_date = models.DateField()
    start_time = models.TimeField(null=True, blank=True)
    end_time = models.TimeField(null=True, blank=True)
    location = models.CharField(max_length=120, blank=True)
    audience = models.CharField(max_length=10, choices=Audience.choices, default=Audience.ALL)
    school_class = models.ForeignKey(
        SchoolClass, null=True, blank=True, on_delete=models.CASCADE, related_name="events",
        help_text="Leave empty for the whole school.",
    )
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["start_date", "start_time"]

    def __str__(self):
        return self.title

    def clean(self):
        _dates_ok(self)


# ---------------------------------------------------------------- exams & grade book
class GradeBoundary(TimeStampedModel):
    grade = models.CharField(max_length=5, unique=True)
    min_percent = models.DecimalField(max_digits=5, decimal_places=2)
    max_percent = models.DecimalField(max_digits=5, decimal_places=2)
    grade_point = models.DecimalField(max_digits=3, decimal_places=2)
    remarks = models.CharField(max_length=60, blank=True)

    class Meta:
        ordering = ["-min_percent"]
        verbose_name_plural = "grade boundaries"

    def __str__(self):
        return f"{self.grade} ({self.min_percent}-{self.max_percent}%)"

    def clean(self):
        if self.min_percent is not None and self.max_percent is not None and self.min_percent > self.max_percent:
            raise ValidationError({"max_percent": "Max must be at least the min."})

    @classmethod
    def for_percent(cls, pct):
        return cls.objects.filter(min_percent__lte=pct, max_percent__gte=pct).first()


class Exam(TimeStampedModel):
    class Term(models.TextChoices):
        CLASS_TEST = "class_test", "Class test"
        FIRST_TERM = "first_term", "First term"
        MID_TERM = "mid_term", "Mid term"
        FINAL = "final", "Final"
        MODEL_TEST = "model_test", "Model test"

    name = models.CharField(max_length=120)
    term = models.CharField(max_length=12, choices=Term.choices, default=Term.FIRST_TERM)
    session = models.ForeignKey(AcademicSession, on_delete=models.PROTECT, related_name="exams")
    school_class = models.ForeignKey(
        SchoolClass, null=True, blank=True, on_delete=models.PROTECT, related_name="exams",
        help_text="Leave empty for all classes.",
    )
    start_date = models.DateField()
    end_date = models.DateField()
    result_date = models.DateField(null=True, blank=True)
    is_published = models.BooleanField(default=False)
    remarks = models.CharField(max_length=255, blank=True)

    class Meta:
        ordering = ["-start_date"]

    def __str__(self):
        return f"{self.name}" + (f" · {self.school_class}" if self.school_class_id else "")

    def clean(self):
        _dates_ok(self)


class Mark(TimeStampedModel):
    class Status(models.TextChoices):
        DRAFT = "draft", "Draft"
        CHECKED = "checked", "Checked"
        APPROVED = "approved", "Approved (HOK)"
        FINAL = "final", "Final (HOA)"

    exam = models.ForeignKey(Exam, on_delete=models.CASCADE, related_name="marks")
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name="marks")
    subject = models.ForeignKey(Subject, on_delete=models.PROTECT, related_name="marks")
    marks_obtained = models.DecimalField(max_digits=6, decimal_places=2)
    full_marks = models.DecimalField(max_digits=6, decimal_places=2, default=Decimal("100"))
    grade = models.CharField(max_length=5, blank=True, editable=False)
    grade_point = models.DecimalField(max_digits=3, decimal_places=2, null=True, blank=True, editable=False)
    subject_comment = models.CharField(max_length=255, blank=True)
    term_comment = models.CharField(max_length=255, blank=True)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.DRAFT, db_index=True)

    class Meta:
        ordering = ["exam", "student__school_class__numeric_order", "student__roll_no", "subject__name"]
        constraints = [models.UniqueConstraint(fields=["exam", "student", "subject"], name="unique_mark")]

    def __str__(self):
        return f"{self.student} {self.subject} {self.marks_obtained}"

    def clean(self):
        if self.marks_obtained is not None and self.full_marks and self.marks_obtained > self.full_marks:
            raise ValidationError({"marks_obtained": "Can't exceed full marks."})
        if self.marks_obtained is not None and self.marks_obtained < 0:
            raise ValidationError({"marks_obtained": "Can't be negative."})

    def save(self, *args, **kwargs):
        if self.full_marks:
            pct = (self.marks_obtained / self.full_marks) * 100
            gb = GradeBoundary.for_percent(round(pct, 2))
            self.grade = gb.grade if gb else ""
            self.grade_point = gb.grade_point if gb else None
        super().save(*args, **kwargs)


class CommentBank(TimeStampedModel):
    category = models.ForeignKey(
        LookupItem, on_delete=models.PROTECT, related_name="+", limit_choices_to={"category": "comment_category"}
    )
    text = models.CharField(max_length=255)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["category__name", "text"]

    def __str__(self):
        return self.text[:60]


class ClassTeacher(TimeStampedModel):
    session = models.ForeignKey(AcademicSession, on_delete=models.PROTECT, related_name="+")
    school_class = models.ForeignKey(SchoolClass, on_delete=models.PROTECT, related_name="+")
    section = models.ForeignKey(Section, on_delete=models.PROTECT, related_name="+")
    teacher = models.ForeignKey(Employee, on_delete=models.PROTECT, related_name="class_teacher_of")

    class Meta:
        ordering = ["school_class__numeric_order", "section__name"]
        constraints = [
            models.UniqueConstraint(fields=["session", "section"], name="one_class_teacher_per_section")
        ]

    def __str__(self):
        return f"{self.section} · {self.teacher}"

    def clean(self):
        if self.section_id and self.school_class_id and self.section.school_class_id != self.school_class_id:
            raise ValidationError({"section": "This section belongs to a different class."})


class TeacherSubject(TimeStampedModel):
    session = models.ForeignKey(AcademicSession, on_delete=models.PROTECT, related_name="+")
    teacher = models.ForeignKey(Employee, on_delete=models.PROTECT, related_name="subjects_taught")
    subject = models.ForeignKey(Subject, on_delete=models.PROTECT, related_name="+")
    school_class = models.ForeignKey(SchoolClass, on_delete=models.PROTECT, related_name="+")
    section = models.ForeignKey(Section, null=True, blank=True, on_delete=models.PROTECT, related_name="+")

    class Meta:
        ordering = ["teacher__first_name", "school_class__numeric_order"]
        constraints = [
            models.UniqueConstraint(
                fields=["session", "subject", "school_class", "section"], name="one_teacher_per_subject_section"
            )
        ]

    def __str__(self):
        return f"{self.teacher} · {self.subject} · {self.school_class}"


# ---------------------------------------------------------------- activities
class Activity(TimeStampedModel):
    name = models.CharField(max_length=150)
    category = models.ForeignKey(
        LookupItem, on_delete=models.PROTECT, related_name="+", limit_choices_to={"category": "activity_category"}
    )
    start_date = models.DateField()
    end_date = models.DateField()
    location = models.CharField(max_length=120, blank=True)
    coordinator = models.ForeignKey(Employee, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    fee = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal("0"))
    capacity = models.PositiveIntegerField(null=True, blank=True)
    requires_consent = models.BooleanField(default=False)
    description = models.TextField(blank=True)

    class Meta:
        ordering = ["-start_date"]
        verbose_name_plural = "activities"

    def __str__(self):
        return self.name

    def clean(self):
        _dates_ok(self)


class ActivityEnrollment(TimeStampedModel):
    class Consent(models.TextChoices):
        NOT_REQUIRED = "not_required", "Not required"
        PENDING = "pending", "Pending"
        SENT = "sent", "Form sent"
        GIVEN = "given", "Given"
        DECLINED = "declined", "Declined"

    activity = models.ForeignKey(Activity, on_delete=models.CASCADE, related_name="enrollments")
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name="activity_enrollments")
    consent = models.CharField(max_length=15, choices=Consent.choices, default=Consent.NOT_REQUIRED)
    attended = models.BooleanField(null=True, blank=True)
    remarks = models.CharField(max_length=255, blank=True)

    class Meta:
        ordering = ["activity", "student__admission_no"]
        constraints = [models.UniqueConstraint(fields=["activity", "student"], name="unique_enrollment")]

    def __str__(self):
        return f"{self.student} → {self.activity}"

    def clean(self):
        if not self.pk and self.activity_id:
            cap = Activity.objects.filter(pk=self.activity_id).values_list("capacity", flat=True).first()
            if cap and ActivityEnrollment.objects.filter(activity_id=self.activity_id).count() >= cap:
                raise ValidationError({"activity": "This activity is full."})


# ---------------------------------------------------------------- cafeteria
class CafeteriaItem(TimeStampedModel):
    class Category(models.TextChoices):
        MEAL = "meal", "Meal"
        SNACK = "snack", "Snack"
        DRINK = "drink", "Drink"
        DESSERT = "dessert", "Dessert"

    name = models.CharField(max_length=100, unique=True)
    category = models.CharField(max_length=10, choices=Category.choices, default=Category.SNACK)
    price = models.DecimalField(max_digits=8, decimal_places=2)
    is_available = models.BooleanField(default=True)

    class Meta:
        ordering = ["category", "name"]

    def __str__(self):
        return self.name


class CafeteriaSale(TimeStampedModel):
    class Buyer(models.TextChoices):
        STUDENT = "student", "Student"
        STAFF = "staff", "Staff"
        GUEST = "guest", "Guest"

    class Payment(models.TextChoices):
        CASH = "cash", "Cash"
        CARD = "card", "Card"
        ACCOUNT = "account", "Student account"

    date = models.DateField(default=timezone.localdate, db_index=True)
    item = models.ForeignKey(CafeteriaItem, on_delete=models.PROTECT, related_name="sales")
    quantity = models.PositiveIntegerField(default=1)
    unit_price = models.DecimalField(max_digits=8, decimal_places=2, null=True, blank=True)
    total = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal("0"), editable=False)
    buyer_type = models.CharField(max_length=10, choices=Buyer.choices, default=Buyer.STUDENT)
    student = models.ForeignKey(Student, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    employee = models.ForeignKey(Employee, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    payment = models.CharField(max_length=10, choices=Payment.choices, default=Payment.CASH)

    class Meta:
        ordering = ["-date", "-id"]

    def __str__(self):
        return f"{self.item} x{self.quantity}"

    def save(self, *args, **kwargs):
        if self.unit_price is None and self.item_id:
            self.unit_price = self.item.price
        self.total = (self.unit_price or 0) * self.quantity
        super().save(*args, **kwargs)


# ---------------------------------------------------------------- incidents & meetings
class Incident(TimeStampedModel):
    class Type(models.TextChoices):
        BEHAVIOUR = "behaviour", "Behaviour"
        INJURY = "injury", "Injury / medical"
        BULLYING = "bullying", "Bullying"
        PROPERTY = "property", "Property damage"
        SAFETY = "safety", "Safety"
        OTHER = "other", "Other"

    class Severity(models.TextChoices):
        LOW = "low", "Low"
        MEDIUM = "medium", "Medium"
        HIGH = "high", "High"

    class Status(models.TextChoices):
        OPEN = "open", "Open"
        IN_PROGRESS = "in_progress", "In progress"
        RESOLVED = "resolved", "Resolved"

    date = models.DateField(default=timezone.localdate, db_index=True)
    title = models.CharField(max_length=150)
    incident_type = models.CharField(max_length=10, choices=Type.choices, default=Type.BEHAVIOUR)
    severity = models.CharField(max_length=6, choices=Severity.choices, default=Severity.LOW)
    student = models.ForeignKey(Student, null=True, blank=True, on_delete=models.SET_NULL, related_name="incidents")
    location = models.CharField(max_length=100, blank=True)
    description = models.TextField()
    action_taken = models.TextField(blank=True)
    parent_informed = models.BooleanField(default=False)
    reported_by = models.ForeignKey(Employee, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.OPEN, db_index=True)

    class Meta:
        ordering = ["-date", "-id"]

    def __str__(self):
        return self.title


class Meeting(TimeStampedModel):
    class Type(models.TextChoices):
        PARENT = "parent", "Parent meeting"
        INTERNAL = "internal", "Internal meeting"

    class Status(models.TextChoices):
        REQUESTED = "requested", "Requested"
        APPROVED = "approved", "Approved"
        REJECTED = "rejected", "Rejected"
        COMPLETED = "completed", "Completed"

    title = models.CharField(max_length=150)
    meeting_type = models.CharField(max_length=10, choices=Type.choices, default=Type.INTERNAL, db_index=True)
    date = models.DateField(db_index=True)
    start_time = models.TimeField()
    end_time = models.TimeField(null=True, blank=True)
    location = models.CharField(max_length=120, blank=True)
    student = models.ForeignKey(Student, null=True, blank=True, on_delete=models.SET_NULL, related_name="meetings")
    requested_by = models.CharField(max_length=120, blank=True)
    host = models.ForeignKey(Employee, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    participants = models.TextField(blank=True)
    agenda = models.TextField(blank=True)
    minutes = models.TextField(blank=True)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.APPROVED, db_index=True)

    class Meta:
        ordering = ["date", "start_time"]

    def __str__(self):
        return self.title


# ---------------------------------------------------------------- email
class EmailLog(TimeStampedModel):
    class Category(models.TextChoices):
        PAYMENT_RECEIVED = "payment_received", "Payment received"
        PAYMENT_DUE = "payment_due", "Payment due"
        STAFF = "staff", "Staff"
        STUDENT = "student", "Student / parent"
        ACTIVITY = "activity", "Activity"
        TRANSPORT = "transport", "Transport"
        ATTENDANCE = "attendance", "Attendance"

    class Status(models.TextChoices):
        QUEUED = "queued", "Queued"
        SENT = "sent", "Sent"
        FAILED = "failed", "Failed"

    category = models.CharField(max_length=20, choices=Category.choices, db_index=True)
    recipients = models.TextField(help_text="Comma-separated email addresses")
    subject = models.CharField(max_length=200)
    body = models.TextField()
    school_class = models.ForeignKey(
        SchoolClass, null=True, blank=True, on_delete=models.SET_NULL, related_name="+",
        help_text="Optional: the class this message was meant for.",
    )
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.QUEUED, db_index=True)
    sent_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.subject
