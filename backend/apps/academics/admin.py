from django.contrib import admin

from .models import AcademicSession, SchoolClass, Section, Subject, SubjectType

admin.site.register(AcademicSession)
admin.site.register(SchoolClass)
admin.site.register(Section)
admin.site.register(SubjectType)
admin.site.register(Subject)
