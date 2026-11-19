from decimal import Decimal

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models

from apps.core.models import LookupItem, TimeStampedModel

LK = LookupItem.Category


def lk(category, **kw):
    """FK to LookupItem limited to one category."""
    return models.ForeignKey(
        LookupItem,
        on_delete=models.PROTECT,
        limit_choices_to={"category": category},
        related_name="+",
        **kw,
    )


class Gender(models.TextChoices):
    MALE = "male", "Male"
    FEMALE = "female", "Female"
    OTHER = "other", "Other"


class Shift(TimeStampedModel):
    """Staff duty shifts and class shifts (morning/day) share this table."""

    class Kind(models.TextChoices):
        STAFF = "staff", "Staff shift"
        CLASS = "class", "Class shift"

    name = models.CharField(max_length=60)
    kind = models.CharField(max_length=10, choices=Kind.choices, default=Kind.STAFF)
    start_time = models.TimeField()
    end_time = models.TimeField()
    late_after_minutes = models.PositiveIntegerField(default=10)
    working_days = models.CharField(max_length=60, default="Sun,Mon,Tue,Wed,Thu")
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["kind", "start_time"]
        constraints = [models.UniqueConstraint(fields=["kind", "name"], name="unique_shift_name")]

    def __str__(self):
        return f"{self.name} ({self.start_time:%H:%M}-{self.end_time:%H:%M})"


class Employee(TimeStampedModel):
    class Status(models.TextChoices):
        ACTIVE = "active", "Active"
        INACTIVE = "inactive", "Inactive"
        RELEASED = "released", "Released"

    employee_id = models.CharField(max_length=20, unique=True)
    first_name = models.CharField(max_length=60)
    last_name = models.CharField(max_length=60, blank=True)
    gender = models.CharField(max_length=10, choices=Gender.choices)
    date_of_birth = models.DateField(null=True, blank=True)
    blood_group = models.CharField(max_length=5, blank=True)
    designation = lk(LK.DESIGNATION)
    department = lk(LK.DEPARTMENT, null=True, blank=True)
    hr_section = lk(LK.HR_SECTION, null=True, blank=True)
    employment_status = lk(LK.EMPLOYMENT_STATUS, null=True, blank=True)
    shift = models.ForeignKey(Shift, null=True, blank=True, on_delete=models.SET_NULL, related_name="employees")
    is_teacher = models.BooleanField(default=False)
    join_date = models.DateField()
    basic_salary = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0"))
    phone = models.CharField(max_length=20, blank=True)
    email = models.EmailField(blank=True)
    present_address = models.TextField(blank=True)
    district = lk(LK.DISTRICT, null=True, blank=True)
    bank = lk(LK.BANK, null=True, blank=True)
    bank_account_no = models.CharField(max_length=40, blank=True)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.ACTIVE, db_index=True)
    release_date = models.DateField(null=True, blank=True)
    release_reason = models.CharField(max_length=255, blank=True)
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="employee"
    )

    class Meta:
        ordering = ["employee_id"]

    def __str__(self):
        return f"{self.first_name} {self.last_name}".strip()


class Holiday(TimeStampedModel):
    class Type(models.TextChoices):
        PUBLIC = "public", "Public holiday"
        SCHOOL = "school", "School holiday"
        OPTIONAL = "optional", "Optional"

    title = models.CharField(max_length=120)
    holiday_type = models.CharField(max_length=10, choices=Type.choices, default=Type.PUBLIC)
    start_date = models.DateField()
    end_date = models.DateField()
    employee = models.ForeignKey(
        Employee, null=True, blank=True, on_delete=models.CASCADE, related_name="holidays",
        help_text="Leave empty for everyone; set for an employee-wise holiday.",
    )
    description = models.CharField(max_length=255, blank=True)

    class Meta:
        ordering = ["-start_date"]

    def __str__(self):
        return self.title

    def clean(self):
        if self.start_date and self.end_date and self.end_date < self.start_date:
            raise ValidationError({"end_date": "End date can't be before the start date."})


class LeaveApplication(TimeStampedModel):
    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        APPROVED = "approved", "Approved"
        REJECTED = "rejected", "Rejected"

    employee = models.ForeignKey(Employee, on_delete=models.CASCADE, related_name="leaves")
    leave_type = lk(LK.LEAVE_TYPE)
    start_date = models.DateField()
    end_date = models.DateField()
    days = models.PositiveIntegerField(default=1, editable=False)
    reason = models.TextField(blank=True)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PENDING, db_index=True)
    remarks = models.CharField(max_length=255, blank=True)

    class Meta:
        ordering = ["-start_date"]

    def __str__(self):
        return f"{self.employee} {self.start_date}"

    def clean(self):
        if self.start_date and self.end_date and self.end_date < self.start_date:
            raise ValidationError({"end_date": "End date can't be before the start date."})

    def save(self, *args, **kwargs):
        self.days = (self.end_date - self.start_date).days + 1
        super().save(*args, **kwargs)


class EmployeeAttendance(TimeStampedModel):
    class Status(models.TextChoices):
        PRESENT = "present", "Present"
        LATE = "late", "Late"
        ABSENT = "absent", "Absent"
        LEAVE = "leave", "On leave"
        HALF_DAY = "half_day", "Half day"

    employee = models.ForeignKey(Employee, on_delete=models.CASCADE, related_name="attendance")
    date = models.DateField(db_index=True)
    in_time = models.TimeField(null=True, blank=True)
    out_time = models.TimeField(null=True, blank=True)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PRESENT)
    remarks = models.CharField(max_length=255, blank=True)

    class Meta:
        ordering = ["-date", "employee__employee_id"]
        constraints = [models.UniqueConstraint(fields=["employee", "date"], name="unique_emp_attendance_day")]

    def __str__(self):
        return f"{self.employee} {self.date}"


class Increment(TimeStampedModel):
    class Kind(models.TextChoices):
        INCREMENT = "increment", "Increment"
        PROMOTION = "promotion", "Promotion"

    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        APPROVED = "approved", "Approved"
        REJECTED = "rejected", "Rejected"

    employee = models.ForeignKey(Employee, on_delete=models.CASCADE, related_name="increments")
    kind = models.CharField(max_length=10, choices=Kind.choices, default=Kind.INCREMENT)
    effective_date = models.DateField()
    previous_salary = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0"))
    increment_amount = models.DecimalField(max_digits=12, decimal_places=2)
    new_designation = lk(LK.DESIGNATION, null=True, blank=True)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PENDING, db_index=True)
    remarks = models.CharField(max_length=255, blank=True)

    class Meta:
        ordering = ["-effective_date"]

    def __str__(self):
        return f"{self.employee} +{self.increment_amount}"

    def save(self, *args, **kwargs):
        if not self.pk and not self.previous_salary and self.employee_id:
            self.previous_salary = self.employee.basic_salary
        super().save(*args, **kwargs)


class PayrollAdjustment(TimeStampedModel):
    """Every one-off pay line: additions, allowances, deductions, advances, bonuses."""

    class Kind(models.TextChoices):
        ADDITION = "addition", "Salary addition"
        NIGHT_ALLOWANCE = "night_allowance", "Night allowance"
        DEDUCTION = "deduction", "Salary deduction"
        FESTIVAL_ADVANCE = "festival_advance", "Festival advance"
        TOKEN_MONEY = "token_money", "Token money"
        FESTIVAL_BONUS = "festival_bonus", "Festival bonus"
        TEAM_LEAD_BONUS = "team_lead_bonus", "Team lead bonus"
        AWARD_BONUS = "award_bonus", "Award bonus"

    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        PAID = "paid", "Paid"

    employee = models.ForeignKey(Employee, on_delete=models.CASCADE, related_name="adjustments")
    kind = models.CharField(max_length=20, choices=Kind.choices, db_index=True)
    month = models.DateField(help_text="Any date in the salary month; stored as given.")
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    title = models.CharField(max_length=120, blank=True, help_text="e.g. Eid-ul-Fitr bonus, Best teacher award")
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PENDING)
    remarks = models.CharField(max_length=255, blank=True)

    class Meta:
        ordering = ["-month", "employee__employee_id"]

    def __str__(self):
        return f"{self.get_kind_display()} {self.employee}"


class Loan(TimeStampedModel):
    class Status(models.TextChoices):
        ACTIVE = "active", "Active"
        CLOSED = "closed", "Closed"

    employee = models.ForeignKey(Employee, on_delete=models.CASCADE, related_name="loans")
    issued_on = models.DateField()
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    monthly_installment = models.DecimalField(max_digits=12, decimal_places=2)
    repaid_amount = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0"))
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.ACTIVE)
    remarks = models.CharField(max_length=255, blank=True)

    class Meta:
        ordering = ["-issued_on"]

    def __str__(self):
        return f"Loan {self.employee} {self.amount}"

    def clean(self):
        if self.amount is not None and self.monthly_installment is not None and self.monthly_installment > self.amount:
            raise ValidationError({"monthly_installment": "Installment can't exceed the loan amount."})
