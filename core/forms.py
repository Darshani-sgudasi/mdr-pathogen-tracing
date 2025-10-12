# core/forms.py
from django import forms
from .models import Patient, ContactLog, TestResult, Ward

class PatientForm(forms.ModelForm):
    class Meta:
        model = Patient
        fields = ['patient_id','name','age','ward','admitted_on','notes','mdr_positive']
        widgets = {'admitted_on': forms.DateTimeInput(attrs={'type':'datetime-local'})}

class ContactLogForm(forms.ModelForm):
    class Meta:
        model = ContactLog
        fields = ['patient','other_patient','staff','timestamp','location','duration_minutes']
        widgets = {'timestamp': forms.DateTimeInput(attrs={'type':'datetime-local'})}

class TestResultForm(forms.ModelForm):
    class Meta:
        model = TestResult
        fields = ['patient','specimen','pathogen','result_positive','reported_on']
        widgets = {'reported_on': forms.DateTimeInput(attrs={'type':'datetime-local'})}

class WardForm(forms.ModelForm):
    class Meta:
        model = Ward
        fields = ['name','floor']
