# core/utils.py
from django.db import models  # for models.Q
from .models import Patient, ContactLog, TestResult, Alert  # import your models

from django.utils import timezone
from datetime import timedelta
import math
from django.core.mail import send_mail
from django.conf import settings

def compute_risk_score(origin_patient, exposed_patient, lookback_hours=72):
    """
    Heuristic returning integer 0..100
    """
    from .models import ContactLog
    now = timezone.now()
    since = now - timedelta(hours=lookback_hours)

    logs = ContactLog.objects.filter(timestamp__gte=since).filter(
        # patient-other_patient either way
        (models.Q(patient=origin_patient, other_patient=exposed_patient) |
         models.Q(patient=exposed_patient, other_patient=origin_patient))
    ) if True else []

    total_duration = 0
    freshest = None
    for l in logs:
        total_duration += (l.duration_minutes or 0)
        if freshest is None or l.timestamp > freshest:
            freshest = l.timestamp

    # Duration -> up to 60 points
    duration_score = min(60, (total_duration / 30.0) * 60)

    # Ward -> 25 points if same ward
    ward_score = 25 if (origin_patient.ward and exposed_patient.ward and origin_patient.ward.id == exposed_patient.ward.id) else 0

    # Recency -> up to 15 points
    recency_score = 0
    if freshest:
        hours_ago = (now - freshest).total_seconds() / 3600.0
        recency_score = max(0, (lookback_hours - hours_ago) / lookback_hours) * 15

    raw = duration_score * 0.5 + ward_score * 0.3 + recency_score * 0.2
    score = max(0, min(100, int(round(raw))))
    return score

def notify_alert(patient, severity, message, via_email=True):
    # minimal notifier
    print(f"[NOTIFY] {patient.patient_id} | {severity} | {message}")
    if via_email and getattr(settings, 'INFECTION_CONTROL_EMAILS', None):
        try:
            send_mail(
                subject=f"[MDR ALERT] {severity} exposure for {patient.patient_id}",
                message=message,
                from_email=getattr(settings, 'DEFAULT_FROM_EMAIL', 'noreply@example.com'),
                recipient_list=getattr(settings, 'INFECTION_CONTROL_EMAILS', []),
                fail_silently=True,
            )
        except Exception as exc:
            print("Email send failed:", exc)
