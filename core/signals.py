# core/signals.py
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.utils import timezone
from datetime import timedelta
from django.db import models
from .models import TestResult, Alert, ExposureChain, ContactLog, Patient
from .utils import compute_risk_score, notify_alert

@receiver(post_save, sender=TestResult)
def handle_positive_result(sender, instance, created, **kwargs):
    if not instance.result_positive:
        return

    patient = instance.patient
    if not patient.mdr_positive:
        patient.mdr_positive = True
        patient.save(update_fields=['mdr_positive'])

    chain = ExposureChain.objects.create(origin_patient=patient,
                                         description=f"{instance.pathogen} positive reported on {instance.reported_on}")

    lookback_hours = 72
    since = timezone.now() - timedelta(hours=lookback_hours)

    contacts = ContactLog.objects.filter(timestamp__gte=since).filter(
        models.Q(patient=patient) | models.Q(other_patient=patient)
    )

    exposed_patient_ids = set()
    for c in contacts:
        if c.patient_id and c.patient_id != patient.id:
            exposed_patient_ids.add(c.patient_id)
        if c.other_patient_id and c.other_patient_id != patient.id:
            exposed_patient_ids.add(c.other_patient_id)

    for pid in exposed_patient_ids:
        try:
            p = Patient.objects.get(pk=pid)
        except Patient.DoesNotExist:
            continue

        score = compute_risk_score(origin_patient=patient, exposed_patient=p, lookback_hours=lookback_hours)

        if score >= 70:
            severity = 'High'
        elif score >= 40:
            severity = 'Medium'
        else:
            severity = 'Low'

        message = f"Potential exposure to {instance.pathogen} from {patient.patient_id}. Risk score: {score}."

        recent_same = Alert.objects.filter(patient=p,
                                           message__icontains=f"exposure to {instance.pathogen} from {patient.patient_id}",
                                           created_on__gte=since)
        if recent_same.exists():
            continue

        alert = Alert.objects.create(patient=p, exposure_chain=chain, message=message, severity=severity)
        try:
            notify_alert(p, severity, message)
            alert.notified = True
            alert.save(update_fields=['notified'])
        except Exception:
            pass
