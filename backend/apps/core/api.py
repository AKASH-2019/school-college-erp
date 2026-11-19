from django.urls import path

from .models import LookupItem
from .options import OptionsView
from .resources import Resource, build_urls

# Every simple master list (designation, unit, bank, ...) is this one resource,
# filtered by ?category=. Permission: any screen that manages a lookup category.
LOOKUP_MENUS = [
    "hr-settings.designation.create-designation",
    "hr-settings.designation.designation-list",
    "hr-settings.hr-department",
    "hr-settings.section.create-section",
    "hr-settings.section.section-list",
    "hr-settings.district.create-district",
    "hr-settings.district.district-list",
    "hr-settings.employment-status",
    "hr-settings.bank",
    "hr-settings.misc-entry.create-misc",
    "hr-settings.misc-entry.misc-list",
    "inventory-management.category-subcategory",
    "inventory-management.unit",
    "inventory-management.brand",
    "inventory-management.store",
    "inventory-management.store-department",
    "inventory-management.store-rack",
    "inventory-management.cost-center",
    "basic-settings.miscellaneous-data",
    "basic-settings.division",
    "basic-settings.teacher-label",
    "basic-settings.comment-bank-category",
    "basic-settings.communication-type",
    "activity-management.activity-category",
]

RESOURCES = [
    Resource(
        "lookups",
        LookupItem,
        menu=LOOKUP_MENUS,
        search=["name", "code", "description"],
        filters={"category": ["exact"], "is_active": ["exact"], "parent": ["exact"]},
        select=["parent"],
    ),
]

urlpatterns = build_urls(RESOURCES, extra=[path("options/", OptionsView.as_view(), name="options")])
