from rest_framework import serializers

from .models import Menu


class MenuSerializer(serializers.ModelSerializer):
    parent_name = serializers.CharField(source="parent.name", read_only=True, default=None)

    class Meta:
        model = Menu
        fields = [
            "id",
            "name",
            "code",
            "parent",
            "parent_name",
            "path",
            "icon",
            "order",
            "audience",
            "is_active",
            "is_implemented",
        ]

    def validate(self, attrs):
        parent = attrs.get("parent", getattr(self.instance, "parent", None))
        if self.instance and parent:
            node = parent
            while node:
                if node.pk == self.instance.pk:
                    raise serializers.ValidationError({"parent": "A menu cannot be its own ancestor."})
                node = node.parent
        return attrs


class PermissionRowSerializer(serializers.Serializer):
    menu = serializers.IntegerField()
    can_view = serializers.BooleanField(default=False)
    can_add = serializers.BooleanField(default=False)
    can_edit = serializers.BooleanField(default=False)
    can_delete = serializers.BooleanField(default=False)
