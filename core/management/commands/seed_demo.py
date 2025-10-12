# core/management/commands/seed_demo.py
from django.core.management.base import BaseCommand
from django.contrib.auth.models import User, Group
from core.models import Ward, Patient, Staff, ContactLog, TestResult
from django.utils import timezone
from datetime import timedelta
import random

class Command(BaseCommand):
    help = "Seed demo wards, patients, staff, contacts, tests"

    def handle(self, *args, **options):
        Ward.objects.all().delete()
        Patient.objects.all().delete()
        Staff.objects.all().delete()
        ContactLog.objects.all().delete()
        TestResult.objects.all().delete()

        wards = ['A','B','C','ICU','General']
        ward_objs = []
        for w in wards:
            ward_objs.append(Ward.objects.create(name=f"Ward {w}", floor=str(random.randint(1,4))))

        patients = []
        for i in range(1, 13):
            p = Patient.objects.create(
                patient_id=f"P{i:03d}",
                name=f"Patient {i}",
                age=random.randint(20,80),
                ward=random.choice(ward_objs),
                admitted_on=timezone.now() - timedelta(days=random.randint(0,10)),
            )
            patients.append(p)

        # Create groups and admin user
        Group.objects.get_or_create(name='Admin')
        Group.objects.get_or_create(name='Doctor')
        Group.objects.get_or_create(name='LabStaff')
        if not User.objects.filter(username='admin').exists():
            User.objects.create_superuser(username='admin', email='admin@example.com', password='adminpass')

        # staff users
        for i in range(1,5):
            u = User.objects.create_user(username=f"doc{i}", password='password')
            Staff.objects.create(user=u, staff_id=f"D{i:03d}", role='Doctor', assigned_ward=random.choice(ward_objs))

        for _ in range(25):
            a, b = random.sample(patients, 2)
            ContactLog.objects.create(patient=a, other_patient=b, timestamp=timezone.now() - timedelta(hours=random.randint(1,72)), location=random.choice(['Ward','Cafeteria','ER','Corridor']), duration_minutes=random.choice([5,10,20,40,80]))

        TestResult.objects.create(patient=patients[1], specimen='Blood', pathogen='MRSA', result_positive=True, reported_on=timezone.now() - timedelta(hours=1))
        self.stdout.write(self.style.SUCCESS('Demo data created.'))
