from django.contrib import admin

# Register your models here.
# core/admin.py
# from django.contrib import admin
from .models import Patient, Contact, Alert

@admin.register(Patient)
class PatientAdmin(admin.ModelAdmin):
    list_display = ('patient_id','name','age','ward','mdr_status','admitted_on')
    list_filter = ('ward','mdr_status')
    search_fields = ('patient_id','name')

@admin.register(Contact)
class ContactAdmin(admin.ModelAdmin):
    list_display = ('patient','contact_patient','contact_date','location')
    list_filter = ('location',)
    search_fields = ('patient__patient_id','contact_patient__patient_id')

@admin.register(Alert)
class AlertAdmin(admin.ModelAdmin):
    list_display = ('patient','severity','timestamp','acknowledged')
    list_filter = ('severity','acknowledged')
    search_fields = ('patient__patient_id','message')
