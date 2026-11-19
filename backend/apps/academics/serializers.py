from rest_framework import serializers

from .models import AcademicSession, SchoolClass, Section, Subject, SubjectType


class AcademicSessionSerializer(serializers.ModelSerializer):
    class Meta:
        model = AcademicSession
        fields = ["id", "name", "start_date", "end_date", "is_current", "is_active"]

    def validate(self, attrs):
        start = attrs.get("start_date", getattr(self.instance, "start_date", None))
        end = attrs.get("end_date", getattr(self.instance, "end_date", None))
        if start and end and end <= start:
            raise serializers.ValidationError({"end_date": "End date must be after the start date."})
        return attrs


class SchoolClassSerializer(serializers.ModelSerializer):
    section_count = serializers.IntegerField(read_only=True)

    class Meta:
        model = SchoolClass
        fields = ["id", "name", "code", "numeric_order", "is_active", "section_count"]


class SectionSerializer(serializers.ModelSerializer):
    class_name = serializers.CharField(source="school_class.name", read_only=True)

    class Meta:
        model = Section
        fields = ["id", "school_class", "class_name", "name", "capacity", "room_no", "is_active"]
        validators = [
            serializers.UniqueTogetherValidator(
                queryset=Section.objects.all(),
                fields=["school_class", "name"],
                message="This class already has a section with that name.",
            )
        ]


class SubjectTypeSerializer(serializers.ModelSerializer):
    class Meta:
        model = SubjectType
        fields = ["id", "name", "description", "is_active"]


class SubjectSerializer(serializers.ModelSerializer):
    subject_type_name = serializers.CharField(source="subject_type.name", read_only=True)
    class_names = serializers.SerializerMethodField()

    class Meta:
        model = Subject
        fields = [
            "id",
            "name",
            "code",
            "subject_type",
            "subject_type_name",
            "classes",
            "class_names",
            "full_marks",
            "pass_marks",
            "is_active",
        ]

    def get_class_names(self, obj):
        return [c.name for c in obj.classes.all()]

    def validate(self, attrs):
        full = attrs.get("full_marks", getattr(self.instance, "full_marks", 100))
        passm = attrs.get("pass_marks", getattr(self.instance, "pass_marks", 33))
        if passm > full:
            raise serializers.ValidationError({"pass_marks": "Pass marks cannot exceed full marks."})
        return attrs
