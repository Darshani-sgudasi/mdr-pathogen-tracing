

# Create your models here.
# core/models.py
from django.db import models
from django.utils import timezone

class Patient(models.Model):
    patient_id = models.CharField(max_length=20, unique=True)
    name = models.CharField(max_length=100)
    age = models.PositiveIntegerField()
    ward = models.CharField(max_length=50)
    admitted_on = models.DateTimeField(default=timezone.now)
    MDR_CHOICES = [('Yes','Yes'), ('No','No')]
    mdr_status = models.CharField(max_length=3, choices=MDR_CHOICES, default='No')

    def __str__(self):
        return f"{self.patient_id} - {self.name}"

    @property
    def is_mdr(self):
        return self.mdr_status == 'Yes'

class Contact(models.Model):
    patient = models.ForeignKey(Patient, on_delete=models.CASCADE, related_name='patient_contacts')
    contact_patient = models.ForeignKey(Patient, on_delete=models.CASCADE, related_name='contacts_with')
    contact_date = models.DateTimeField()
    location = models.CharField(max_length=100, blank=True)

    def __str__(self):
        return f"{self.patient} <-> {self.contact_patient} at {self.contact_date}"

class Alert(models.Model):
    SEVERITY = [('Low','Low'), ('Medium','Medium'), ('High','High')]
    patient = models.ForeignKey(Patient, on_delete=models.CASCADE, related_name='alerts')
    message = models.TextField()
    severity = models.CharField(max_length=6, choices=SEVERITY, default='Low')
    timestamp = models.DateTimeField(auto_now_add=True)
    acknowledged = models.BooleanField(default=False)

    def __str__(self):
        return f"[{self.severity}] {self.patient} - {self.timestamp:%Y-%m-%d %H:%M}"
