from django.conf import settings
from django.db import models


class TimeStampedModel(models.Model):
    """Base for every ERP table: audit timestamps + who created/updated."""

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="+",
        editable=False,
    )
    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="+",
        editable=False,
    )

    class Meta:
        abstract = True


class LookupItem(TimeStampedModel):
    """
    Simple master lists that only need a name: designations, departments,
    districts, banks, units, brands, fee heads, ... One table, many categories.
    Screens like "Designation List" or "Unit" are this table filtered by category.
    """

    class Category(models.TextChoices):
        DESIGNATION = "designation", "Designation"
        DEPARTMENT = "department", "HR Department"
        HR_SECTION = "hr_section", "HR Section"
        DISTRICT = "district", "District"
        EMPLOYMENT_STATUS = "employment_status", "Employment Status"
        BANK = "bank", "Bank"
        HR_MISC = "hr_misc", "HR Misc."
        LEAVE_TYPE = "leave_type", "Leave Type"
        ITEM_CATEGORY = "item_category", "Item Category"
        UNIT = "unit", "Unit"
        BRAND = "brand", "Brand"
        STORE = "store", "Store"
        STORE_DEPARTMENT = "store_department", "Store Department"
        STORE_RACK = "store_rack", "Store Rack"
        COST_CENTER = "cost_center", "Cost Center"
        FEE_HEAD = "fee_head", "Fee Head"
        BOOK_CATEGORY = "book_category", "Book Category"
        ACTIVITY_CATEGORY = "activity_category", "Activity Category"
        COMMENT_CATEGORY = "comment_category", "Comment Bank Category"
        COMMUNICATION_TYPE = "communication_type", "Communication Type"
        DIVISION = "division", "Division"
        TEACHER_LABEL = "teacher_label", "Teacher Label"
        MISC = "misc", "Miscellaneous"

    category = models.CharField(max_length=30, choices=Category.choices, db_index=True)
    name = models.CharField(max_length=120)
    code = models.CharField(max_length=30, blank=True)
    parent = models.ForeignKey(
        "self", null=True, blank=True, on_delete=models.SET_NULL, related_name="children",
        help_text="Optional, e.g. sub-category under a category.",
    )
    description = models.CharField(max_length=255, blank=True)
    order = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["category", "order", "name"]
        constraints = [
            models.UniqueConstraint(fields=["category", "name"], name="unique_lookup_name_per_category")
        ]

    def __str__(self):
        return self.name
