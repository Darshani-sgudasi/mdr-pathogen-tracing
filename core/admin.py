# core/admin.py
from django.contrib import admin
from .models import Ward, Patient, Staff, ContactLog, TestResult, ExposureChain, Alert

admin.site.register(Ward)

@admin.register(Patient)
class PatientAdmin(admin.ModelAdmin):
    list_display = ('patient_id','name','ward','mdr_positive','admitted_on')
    list_filter = ('ward','mdr_positive')
    search_fields = ('patient_id','name')

@admin.register(Staff)
class StaffAdmin(admin.ModelAdmin):
    list_display = ('staff_id','user','role','assigned_ward')
    search_fields = ('staff_id','user__username')

@admin.register(ContactLog)
class ContactLogAdmin(admin.ModelAdmin):
    list_display = ('timestamp','patient','other_patient','staff','location','duration_minutes')
    list_filter = ('location',)

@admin.register(TestResult)
class TestResultAdmin(admin.ModelAdmin):
    list_display = ('patient','pathogen','result_positive','reported_on','uploaded_by')
    list_filter = ('pathogen','result_positive')

admin.site.register(ExposureChain)

@admin.register(Alert)
class AlertAdmin(admin.ModelAdmin):
    list_display = ('patient','severity','created_on','acknowledged','notified')
    list_filter = ('severity','acknowledged','notified')
