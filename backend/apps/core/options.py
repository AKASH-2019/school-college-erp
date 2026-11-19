"""
Dropdown options for every form, from one endpoint:

    GET /api/options/?include=classes,sections,employees,lk.designation

Apps register their sources in AppConfig.ready() with register_option().
Keys starting with "lk." are LookupItem categories, e.g. lk.designation.
"""

from rest_framework.response import Response
from rest_framework.views import APIView

from .permissions import IsStaffUser

_SOURCES = {}


def register_option(key, fn):
    """fn() -> iterable of dicts with at least id and name."""
    _SOURCES[key] = fn


def _lookup(category):
    from .models import LookupItem

    return LookupItem.objects.filter(category=category, is_active=True).values("id", "name", "parent_id")


class OptionsView(APIView):
    permission_classes = [IsStaffUser]

    def get(self, request):
        wanted = [k.strip() for k in request.query_params.get("include", "").split(",") if k.strip()]
        out = {}
        for key in wanted:
            if key.startswith("lk."):
                out[key] = list(_lookup(key[3:]))
            elif key in _SOURCES:
                out[key] = list(_SOURCES[key]())
        return Response(out)
