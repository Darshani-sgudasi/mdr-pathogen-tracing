# core/management/commands/seed_demo.py
from django.core.management.base import BaseCommand
from core.models import Patient, Contact
from django.utils import timezone
from datetime import timedelta
import random

class Command(BaseCommand):
    help = "Seed demo patients and contacts"

    def handle(self, *args, **kwargs):
        Patient.objects.all().delete()
        Contact.objects.all().delete()

        wards = ['A','B','C','ICU','General']
        # create patients
        for i in range(1, 11):
            p = Patient.objects.create(
                patient_id=f"P{i:03d}",
                name=f"Patient {i}",
                age=random.randint(20,80),
                ward=random.choice(wards),
                admitted_on=timezone.now() - timedelta(days=random.randint(0,10)),
                mdr_status='Yes' if i in [2,7] else 'No'
            )
        patients = list(Patient.objects.all())
        # create contacts
        for _ in range(15):
            a, b = random.sample(patients, 2)
            Contact.objects.create(
                patient=a,
                contact_patient=b,
                contact_date=timezone.now() - timedelta(hours=random.randint(1,72)),
                location=random.choice(['Ward','Cafeteria','ER','Corridor'])
            )
        self.stdout.write(self.style.SUCCESS('Seeded demo data.'))
