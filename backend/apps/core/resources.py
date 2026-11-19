"""
Declarative API resources.

Most ERP screens are "a table with a form": list, search, filter, create,
edit, delete, sometimes approve/post. Instead of writing a serializer and a
ViewSet for each, a module lists its resources:

    RESOURCES = [
        Resource(
            "employees", Employee,
            menu=["hr-and-attendance.employee.employee-list", "hr-and-attendance.employee.create-employee"],
            search=["employee_id", "first_name", "last_name", "phone"],
            filters={"designation": ["exact"], "status": ["exact"], "join_date": ["gte", "lte"]},
            select=["designation", "department"],
            transitions={"approve": {"status": "approved"}},
        ),
    ]
    urlpatterns = build_urls(RESOURCES)

Every response row also carries `<fk>_label` (str of the related object),
`<m2m>_labels` and `<choice>_display`, so the frontend can show names
without extra requests.
"""

from django.core.exceptions import ValidationError as DjangoValidationError
from django.db.models import ProtectedError
from django.utils import timezone
from rest_framework import serializers
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response
from rest_framework.routers import DefaultRouter

from .viewsets import ERPModelViewSet

AUDIT_FIELDS = ("created_by", "updated_by")


class LabelledSerializer(serializers.ModelSerializer):
    """ModelSerializer that adds readable labels and runs Model.clean()."""

    def to_representation(self, obj):
        data = super().to_representation(obj)
        meta = obj._meta
        for f in meta.concrete_fields:
            if f.name in AUDIT_FIELDS:
                continue
            if f.is_relation:
                rel = getattr(obj, f.name, None)
                data[f"{f.name}_label"] = str(rel) if rel is not None else None
            elif f.choices:
                data[f"{f.name}_display"] = getattr(obj, f"get_{f.name}_display")()
        for f in meta.many_to_many:
            data[f"{f.name}_labels"] = [str(x) for x in getattr(obj, f.name).all()]
        return data

    def validate(self, attrs):
        attrs = super().validate(attrs)
        model = self.Meta.model
        m2m = {f.name for f in model._meta.many_to_many}
        plain = {k: v for k, v in attrs.items() if k not in m2m}
        if self.instance is not None:
            inst = model.objects.get(pk=self.instance.pk)
            for k, v in plain.items():
                setattr(inst, k, v)
        else:
            inst = model(**plain)
        try:
            inst.clean()
        except DjangoValidationError as e:
            raise serializers.ValidationError(e.message_dict if hasattr(e, "message_dict") else e.messages)
        return attrs


def make_serializer(model, read_only=(), exclude_fields=()):
    meta = type(
        "Meta",
        (),
        {
            "model": model,
            "exclude": list(AUDIT_FIELDS) + list(exclude_fields),
            "read_only_fields": list(read_only),
        },
    )
    return type(f"{model.__name__}Serializer", (LabelledSerializer,), {"Meta": meta})


class Resource:
    def __init__(
        self,
        route,
        model,
        menu,
        search=(),
        filters=None,
        ordering=None,
        select=(),
        prefetch=(),
        read_only=(),
        transitions=None,
        filterset_class=None,
        queryset=None,
        serializer_class=None,
        viewset_base=ERPModelViewSet,
    ):
        self.route = route
        self.model = model
        self.menu = menu
        self.search = list(search)
        self.filters = filters or {}
        self.ordering = ordering
        self.select = list(select)
        self.prefetch = list(prefetch)
        self.read_only = list(read_only)
        self.transitions = transitions or {}
        self.filterset_class = filterset_class
        self.queryset = queryset
        self.serializer_class = serializer_class
        self.viewset_base = viewset_base

    def build_viewset(self):
        res = self
        qs = self.queryset if self.queryset is not None else self.model.objects.all()
        if self.select:
            qs = qs.select_related(*self.select)
        if self.prefetch:
            qs = qs.prefetch_related(*self.prefetch)
        if self.ordering:
            qs = qs.order_by(*self.ordering)

        attrs = {
            "menu_code": self.menu,
            "queryset": qs,
            "serializer_class": self.serializer_class or make_serializer(self.model, self.read_only),
            "search_fields": self.search,
            "ordering_fields": "__all__",
            "menu_action_flags": {name: "edit" for name in self.transitions},
            "perform_destroy": _protected_destroy,
        }
        if self.filterset_class:
            attrs["filterset_class"] = self.filterset_class
        else:
            attrs["filterset_fields"] = self.filters

        for name, changes in self.transitions.items():
            attrs[name] = _make_transition(name, changes)

        return type(f"{self.model.__name__}ViewSet", (res.viewset_base,), attrs)


def _protected_destroy(self, instance):
    try:
        instance.delete()
    except ProtectedError:
        raise ValidationError(
            f"'{instance}' is used by other records and can't be deleted. Mark it inactive instead."
        )


def _make_transition(name, changes):
    """
    changes: {"status": "approved"} or a callable(instance, request) that
    mutates the instance (and may raise ValidationError).
    Special value "__now__" stores the current time, "__today__" today's date.
    """

    def handler(self, request, pk=None):
        obj = self.get_object()
        if callable(changes):
            changes(obj, request)
        else:
            for field, value in changes.items():
                if value == "__now__":
                    value = timezone.now()
                elif value == "__today__":
                    value = timezone.localdate()
                setattr(obj, field, value)
        if hasattr(obj, "updated_by"):
            obj.updated_by = request.user
        obj.save()
        return Response(self.get_serializer(obj).data)

    handler.__name__ = name
    return action(detail=True, methods=["post"], url_path=name.replace("_", "-"))(handler)


def build_urls(resources, extra=None):
    router = DefaultRouter()
    for r in resources:
        router.register(r.route, r.build_viewset(), basename=r.route)
    return list(extra or []) + router.urls
