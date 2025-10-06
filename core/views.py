from django.db import models


# Create your views here.

# core/views.py
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.db.models import Count
from django.http import JsonResponse, HttpResponse
from django.contrib import messages
from .models import Patient, Contact, Alert
from .forms import PatientForm, ContactForm
from django.utils import timezone
import csv
from datetime import timedelta

def home_redirect(request):
    return redirect('core:dashboard')

@login_required
def dashboard(request):
    total_patients = Patient.objects.count()
    mdr_count = Patient.objects.filter(mdr_status='Yes').count()
    active_alerts = Alert.objects.filter(acknowledged=False).count()
    # MDR per ward for Chart.js
    ward_data = Patient.objects.values('ward').annotate(mdr_cases=Count('id', filter=models.Q(mdr_status='Yes')))
    ward_labels = [d['ward'] for d in ward_data]
    ward_values = [d['mdr_cases'] for d in ward_data]
    context = {
        'total_patients': total_patients,
        'mdr_count': mdr_count,
        'active_alerts': active_alerts,
        'ward_labels': ward_labels,
        'ward_values': ward_values,
    }
    return render(request, 'core/dashboard.html', context)

@login_required
def patients_list(request):
    patients = Patient.objects.all().order_by('-admitted_on')
    return render(request, 'core/patients.html', {'patients': patients})

@login_required
def patient_add(request):
    if request.method == 'POST':
        form = PatientForm(request.POST)
        if form.is_valid():
            p = form.save()
            messages.success(request, 'Patient added.')
            # If patient is MDR positive on create, run exposure checks (optional)
            if p.is_mdr:
                _generate_alerts_for_mdr(p)
            return redirect('core:patients')
    else:
        form = PatientForm()
    return render(request, 'core/patient_form.html', {'form': form, 'title': 'Add Patient'})

@login_required
def patient_edit(request, pk):
    p = get_object_or_404(Patient, pk=pk)
    if request.method == 'POST':
        form = PatientForm(request.POST, instance=p)
        if form.is_valid():
            prev_mdr = p.mdr_status
            p = form.save()
            messages.success(request, 'Patient updated.')
            # If MDR status changed to Yes, generate alerts for recent contacts
            if prev_mdr != 'Yes' and p.mdr_status == 'Yes':
                _generate_alerts_for_mdr(p)
            return redirect('core:patients')
    else:
        form = PatientForm(instance=p)
    return render(request, 'core/patient_form.html', {'form': form, 'title': 'Edit Patient'})

@login_required
def contacts_list(request):
    contacts = Contact.objects.select_related('patient','contact_patient').order_by('-contact_date')
    return render(request, 'core/contacts.html', {'contacts': contacts})

@login_required
def contact_add(request):
    if request.method == 'POST':
        form = ContactForm(request.POST)
        if form.is_valid():
            contact = form.save()
            messages.success(request, 'Contact saved.')
            # After saving contact, check if either is MDR and create alerts for other
            if contact.patient.is_mdr:
                _generate_alerts_for_mdr(contact.patient, within_hours=48)
            if contact.contact_patient.is_mdr:
                _generate_alerts_for_mdr(contact.contact_patient, within_hours=48)
            return redirect('core:contacts')
    else:
        form = ContactForm()
    return render(request, 'core/contact_form.html', {'form': form})

@login_required
def alerts_list(request):
    alerts = Alert.objects.select_related('patient').order_by('-timestamp')
    return render(request, 'core/alerts.html', {'alerts': alerts})

@login_required
def acknowledge_alert(request, pk):
    if request.method == 'POST':
        alert = get_object_or_404(Alert, pk=pk)
        alert.acknowledged = True
        alert.save()
        return JsonResponse({'status':'ok'})
    return JsonResponse({'status':'fail'}, status=400)

def _generate_alerts_for_mdr(mdr_patient, within_hours=48):
    """
    Find contacts with this MDR patient within the last `within_hours` hours and create alerts.
    Avoid duplicate alerts for the same patient by checking existing recent alerts.
    """
    since = timezone.now() - timedelta(hours=within_hours)
    # contacts where mdr_patient was either patient or contact_patient
    contacts = Contact.objects.filter(
        (models.Q(patient=mdr_patient) | models.Q(contact_patient=mdr_patient)),
        contact_date__gte=since
    )

    # For each related patient, generate an alert
    related_patient_ids = set()
    for c in contacts:
        if c.patient_id and c.patient.id != mdr_patient.id:
            related_patient_ids.add(c.patient.id)
        if c.contact_patient_id and c.contact_patient.id != mdr_patient.id:
            related_patient_ids.add(c.contact_patient.id)

    for pid in related_patient_ids:
        p = Patient.objects.get(id=pid)
        existing = Alert.objects.filter(patient=p, message__icontains=f"Exposed to {mdr_patient.patient_id}", timestamp__gte=since)
        if existing.exists():
            continue
        # set severity based on time proximity or other heuristics
        severity = 'High'
        msg = f"Potential exposure: Patient {p.patient_id} may have been exposed to MDR patient {mdr_patient.patient_id} (contact within last {within_hours} hours)."
        Alert.objects.create(patient=p, message=msg, severity=severity)

@login_required
def import_patients_csv(request):
    if request.method == 'POST' and request.FILES.get('csvfile'):
        csvfile = request.FILES['csvfile']
        decoded = csvfile.read().decode('utf-8').splitlines()
        reader = csv.DictReader(decoded)
        created = 0
        for row in reader:
            obj, created_flag = Patient.objects.get_or_create(
                patient_id = row.get('patient_id') or row.get('id'),
                defaults = {
                    'name': row.get('name','Unknown'),
                    'age': int(row.get('age') or 0),
                    'ward': row.get('ward','General'),
                    'mdr_status': row.get('mdr_status','No') if row.get('mdr_status') in ['Yes','No'] else 'No',
                }
            )
            if created_flag:
                created += 1
        messages.success(request, f'Imported {created} patients.')
    return redirect('core:patients')

@login_required
def generate_daily_report(request):
    # CSV of today's alerts and current MDR patients
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="daily_mdr_report.csv"'
    writer = csv.writer(response)
    writer.writerow(['Type','patient_id','name','ward','mdr_status','alert_message','severity','timestamp'])
    today = timezone.now().date()
    # MDR patients
    for p in Patient.objects.filter(mdr_status='Yes'):
        writer.writerow(['MDR', p.patient_id, p.name, p.ward, p.mdr_status, '', '', ''])
    # Alerts for today
    for a in Alert.objects.filter(timestamp__date=today):
        writer.writerow(['ALERT', a.patient.patient_id, a.patient.name, a.patient.ward, a.patient.mdr_status, a.message, a.severity, a.timestamp])
    return response
