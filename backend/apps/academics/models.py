from django.core.exceptions import ValidationError
from django.db import models, transaction

from apps.core.models import TimeStampedModel


class AcademicSession(TimeStampedModel):
    """An academic year, e.g. "2026-2027". Exactly one can be current."""

    name = models.CharField(max_length=50, unique=True)
    start_date = models.DateField()
    end_date = models.DateField()
    is_current = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["-start_date"]

    def __str__(self):
        return self.name

    def clean(self):
        if self.start_date and self.end_date and self.end_date <= self.start_date:
            raise ValidationError({"end_date": "End date must be after the start date."})

    def save(self, *args, **kwargs):
        with transaction.atomic():
            if self.is_current:
                AcademicSession.objects.exclude(pk=self.pk).filter(is_current=True).update(is_current=False)
            super().save(*args, **kwargs)

    @classmethod
    def current(cls):
        return cls.objects.filter(is_current=True).first()


class SchoolClass(TimeStampedModel):
    """A grade/class, e.g. "Class 1", "Grade 10", "Play Group"."""

    name = models.CharField(max_length=50, unique=True)
    code = models.CharField(max_length=20, unique=True)
    numeric_order = models.PositiveIntegerField(
        default=0, help_text="Sort order and promotion sequence (Class 1 = 1, Class 2 = 2, ...)."
    )
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["numeric_order", "name"]
        verbose_name_plural = "classes"

    def __str__(self):
        return self.name


class Section(TimeStampedModel):
    """A section within a class, e.g. Class 5 - "A"."""

    school_class = models.ForeignKey(SchoolClass, on_delete=models.PROTECT, related_name="sections")
    name = models.CharField(max_length=30)
    capacity = models.PositiveIntegerField(null=True, blank=True)
    room_no = models.CharField(max_length=30, blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["school_class__numeric_order", "name"]
        constraints = [
            models.UniqueConstraint(fields=["school_class", "name"], name="unique_section_per_class")
        ]

    def __str__(self):
        return f"{self.school_class.name} - {self.name}"


class SubjectType(TimeStampedModel):
    """Compulsory, Optional, Elective, Co-curricular, ..."""

    name = models.CharField(max_length=50, unique=True)
    description = models.CharField(max_length=255, blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class Subject(TimeStampedModel):
    name = models.CharField(max_length=100)
    code = models.CharField(max_length=20, unique=True)
    subject_type = models.ForeignKey(SubjectType, on_delete=models.PROTECT, related_name="subjects")
    classes = models.ManyToManyField(SchoolClass, related_name="subjects", blank=True)
    full_marks = models.PositiveIntegerField(default=100)
    pass_marks = models.PositiveIntegerField(default=33)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return f"{self.name} ({self.code})"

    def clean(self):
        if self.pass_marks > self.full_marks:
            raise ValidationError({"pass_marks": "Pass marks cannot exceed full marks."})
