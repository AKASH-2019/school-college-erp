from rest_framework import viewsets

from .permissions import MenuPermission


class ERPModelViewSet(viewsets.ModelViewSet):
    """
    Base ViewSet for ERP CRUD screens.

    Subclasses set:
        menu_code = "basic-settings.class-list"
    and get menu-permission checks + created_by/updated_by stamping for free.
    """

    permission_classes = [MenuPermission]
    menu_code = None

    def perform_create(self, serializer):
        fields = {f.name for f in serializer.Meta.model._meta.get_fields()}
        extra = {}
        if "created_by" in fields:
            extra["created_by"] = self.request.user
        if "updated_by" in fields:
            extra["updated_by"] = self.request.user
        serializer.save(**extra)

    def perform_update(self, serializer):
        fields = {f.name for f in serializer.Meta.model._meta.get_fields()}
        extra = {"updated_by": self.request.user} if "updated_by" in fields else {}
        serializer.save(**extra)
