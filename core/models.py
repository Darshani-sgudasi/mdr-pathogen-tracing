# core/models.py
from django.db import models
from django.utils import timezone
from django.contrib.auth import get_user_model

User = get_user_model()

class Ward(models.Model):
    name = models.CharField(max_length=64, unique=True)
    floor = models.CharField(max_length=32, blank=True)

    def __str__(self):
        return self.name

class Patient(models.Model):
    patient_id = models.CharField(max_length=30, unique=True)
    name = models.CharField(max_length=200)
    age = models.PositiveSmallIntegerField(null=True, blank=True)
    ward = models.ForeignKey(Ward, on_delete=models.SET_NULL, null=True, blank=True)
    admitted_on = models.DateTimeField(default=timezone.now)
    mdr_positive = models.BooleanField(default=False)
    notes = models.TextField(blank=True)

    def __str__(self):
        return f"{self.patient_id} - {self.name}"

class Staff(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    staff_id = models.CharField(max_length=30, unique=True)
    role = models.CharField(
        max_length=50,
        choices=[('Doctor','Doctor'),('Nurse','Nurse'),('LabStaff','LabStaff'),('Other','Other')]
    )
    assigned_ward = models.ForeignKey(Ward, on_delete=models.SET_NULL, null=True, blank=True)

    def __str__(self):
        return f"{self.staff_id} - {self.user.get_full_name() or self.user.username}"

class ContactLog(models.Model):
    timestamp = models.DateTimeField(default=timezone.now)
    patient = models.ForeignKey(Patient, on_delete=models.CASCADE, related_name='contacts')
    staff = models.ForeignKey(Staff, on_delete=models.CASCADE, null=True, blank=True, related_name='contacts')
    other_patient = models.ForeignKey(Patient, on_delete=models.CASCADE, null=True, blank=True, related_name='other_contacts')
    location = models.CharField(max_length=200, blank=True)
    duration_minutes = models.PositiveIntegerField(default=0)

    def __str__(self):
        if self.other_patient:
            return f"{self.patient} <-> {self.other_patient} at {self.timestamp}"
        if self.staff:
            return f"{self.patient} <-> {self.staff} at {self.timestamp}"
        return f"{self.patient} @ {self.location} at {self.timestamp}"

class TestResult(models.Model):
    patient = models.ForeignKey(Patient, on_delete=models.CASCADE, related_name='tests')
    specimen = models.CharField(max_length=128, blank=True)
    pathogen = models.CharField(max_length=128)
    result_positive = models.BooleanField(default=False)
    reported_on = models.DateTimeField(default=timezone.now)
    uploaded_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)

    def __str__(self):
        return f"{self.patient.patient_id} - {self.pathogen} - {'POS' if self.result_positive else 'NEG'}"

class ExposureChain(models.Model):
    origin_patient = models.ForeignKey(Patient, on_delete=models.CASCADE, related_name='origin_chains')
    created_on = models.DateTimeField(auto_now_add=True)
    description = models.TextField(blank=True)

    def __str__(self):
        return f"Chain from {self.origin_patient.patient_id} at {self.created_on:%Y-%m-%d %H:%M}"

class Alert(models.Model):
    SEVERITY_CHOICES = [('Low','Low'),('Medium','Medium'),('High','High')]
    patient = models.ForeignKey(Patient, on_delete=models.CASCADE, related_name='alerts')
    exposure_chain = models.ForeignKey(ExposureChain, on_delete=models.SET_NULL, null=True, blank=True)
    message = models.TextField()
    severity = models.CharField(max_length=10, choices=SEVERITY_CHOICES, default='Low')
    created_on = models.DateTimeField(auto_now_add=True)
    acknowledged = models.BooleanField(default=False)
    notified = models.BooleanField(default=False)

    def __str__(self):
        return f"[{self.severity}] {self.patient.patient_id} - {self.created_on:%Y-%m-%d %H:%M}"
