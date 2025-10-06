# core/forms.py
from django import forms
from .models import Patient, Contact

class PatientForm(forms.ModelForm):
    class Meta:
        model = Patient
        fields = ['patient_id','name','age','ward','admitted_on','mdr_status']
        widgets = {
            'admitted_on': forms.DateTimeInput(attrs={'type':'datetime-local'}),
        }

class ContactForm(forms.ModelForm):
    class Meta:
        model = Contact
        fields = ['patient','contact_patient','contact_date','location']
        widgets = {
            'contact_date': forms.DateTimeInput(attrs={'type':'datetime-local'}),
        }
