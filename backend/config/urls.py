from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/auth/", include("apps.accounts.urls_auth")),
    path("api/", include("apps.accounts.urls")),
    path("api/", include("apps.menus.urls")),
    path("api/", include("apps.core.api")),  # /api/options/, /api/lookups/
    path("api/academics/", include("apps.academics.urls")),
    path("api/hr/", include("apps.hr.api")),
    path("api/students/", include("apps.students.api")),
    path("api/admissions/", include("apps.admissions.api")),
    path("api/accounting/", include("apps.accounting.api")),
    path("api/inventory/", include("apps.inventory.api")),
    path("api/library/", include("apps.library.api")),
    path("api/campus/", include("apps.campus.api")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
