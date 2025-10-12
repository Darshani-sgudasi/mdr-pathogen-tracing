# core/views.py
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse, HttpResponse, HttpResponseBadRequest
from django.contrib import messages
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt
from .models import Patient, Ward, ContactLog, TestResult, Alert
from .forms import PatientForm, ContactLogForm, TestResultForm, WardForm
from django.db.models import Count
from django.conf import settings
from functools import wraps
import json

# ---------- API key decorator ----------
def require_api_key(view_func):
    @wraps(view_func)
    def _wrapped(request, *args, **kwargs):
        key = request.headers.get('X-API-KEY') or request.GET.get('api_key') or request.POST.get('api_key')
        if not key or key != getattr(settings, 'CORE_API_KEY', None):
            return JsonResponse({'error': 'invalid API key'}, status=401)
        return view_func(request, *args, **kwargs)
    return _wrapped

# ---------- Dashboard redirect ----------
@login_required
def dashboard_redirect(request):
    user = request.user
    if user.groups.filter(name='Admin').exists():
        return redirect('core:admin_dashboard')
    if user.groups.filter(name='Doctor').exists():
        return redirect('core:doctor_dashboard')
    if user.groups.filter(name='LabStaff').exists():
        return redirect('core:lab_dashboard')
    return redirect('core:unified_dashboard')

@login_required
def unified_dashboard(request):
    total = Patient.objects.count()
    mdr = Patient.objects.filter(mdr_positive=True).count()
    active_alerts = Alert.objects.filter(acknowledged=False).count()

    ward_qs = Patient.objects.filter(mdr_positive=True).values('ward__name').annotate(count=Count('id'))
    ward_labels = [x['ward__name'] or 'Unknown' for x in ward_qs]
    ward_values = [x['count'] for x in ward_qs]

    sev_qs = Alert.objects.filter(acknowledged=False).values('severity').annotate(count=Count('id'))
    severity_map = {'High':0, 'Medium':0, 'Low':0}
    for s in sev_qs:
        severity_map[s['severity']] = s['count']
    severity_values = [severity_map['High'], severity_map['Medium'], severity_map['Low']]

    context = {'total': total, 'mdr': mdr, 'alerts': active_alerts,
               'ward_labels': ward_labels, 'ward_values': ward_values,
               'severity_values': severity_values}
    return render(request, 'core/dashboard_unified.html', context)

@login_required
def admin_dashboard(request): return unified_dashboard(request)
@login_required
def doctor_dashboard(request): return unified_dashboard(request)
@login_required
def lab_dashboard(request): return unified_dashboard(request)

# ---------- Patients ----------
@login_required
def patients_list(request):
    patients = Patient.objects.order_by('-admitted_on')
    return render(request, 'core/patients.html', {'patients': patients})

@login_required
def patient_add(request):
    if request.method == 'POST':
        form = PatientForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Patient added.")
            return redirect('core:patients')
    else:
        form = PatientForm()
    return render(request, 'core/patient_form.html', {'form': form})

@login_required
def patient_edit(request, pk):
    p = get_object_or_404(Patient, pk=pk)
    if request.method == 'POST':
        form = PatientForm(request.POST, instance=p)
        if form.is_valid():
            form.save()
            messages.success(request, "Patient updated.")
            return redirect('core:patients')
    else:
        form = PatientForm(instance=p)
    return render(request, 'core/patient_form.html', {'form': form})

# ---------- Contacts ----------
@login_required
def contacts_list(request):
    contacts = ContactLog.objects.select_related('patient','other_patient','staff').order_by('-timestamp')
    return render(request, 'core/contacts.html', {'contacts': contacts})

@login_required
def contact_add(request):
    if request.method == 'POST':
        form = ContactLogForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Contact logged.")
            return redirect('core:contacts')
    else:
        form = ContactLogForm()
    return render(request, 'core/contact_form.html', {'form': form})

# ---------- Test Results ----------
@login_required
def test_results(request):
    results = TestResult.objects.select_related('patient').order_by('-reported_on')
    return render(request, 'core/test_results.html', {'results': results})

@login_required
def testresult_add(request):
    if request.method == 'POST':
        form = TestResultForm(request.POST)
        if form.is_valid():
            tr = form.save(commit=False)
            tr.uploaded_by = request.user
            tr.save()
            messages.success(request, "Test result saved.")
            return redirect('core:test_results')
    else:
        form = TestResultForm()
    return render(request, 'core/testresult_form.html', {'form': form})

# ---------- Alerts ----------
@login_required
def alerts_list(request):
    alerts = Alert.objects.select_related('patient').order_by('-created_on')
    return render(request, 'core/alerts.html', {'alerts': alerts})

@login_required
def acknowledge_alert(request, pk):
    if request.method == 'POST':
        a = get_object_or_404(Alert, pk=pk)
        a.acknowledged = True
        a.save(update_fields=['acknowledged'])
        return JsonResponse({'status':'ok'})
    return HttpResponseBadRequest("Invalid method")

# ---------- API ingest ----------
@csrf_exempt
@require_api_key
def api_ingest_event(request):
    if request.method != 'POST':
        return JsonResponse({'error': 'POST required'}, status=400)
    try:
        payload = json.loads(request.body)
    except Exception:
        return JsonResponse({'error': 'invalid json'}, status=400)

    pid = payload.get('patient_id')
    if not pid:
        return JsonResponse({'error': 'patient_id required'}, status=400)
    try:
        patient = Patient.objects.get(patient_id=pid)
    except Patient.DoesNotExist:
        return JsonResponse({'error': 'patient not found'}, status=404)

    ts = payload.get('timestamp')
    try:
        if ts:
            timestamp = timezone.datetime.fromisoformat(ts.replace('Z', '+00:00'))
        else:
            timestamp = timezone.now()
    except Exception:
        timestamp = timezone.now()

    other_pid = payload.get('other_patient_id')
    other_patient = None
    if other_pid:
        try:
            other_patient = Patient.objects.get(patient_id=other_pid)
        except Patient.DoesNotExist:
            other_patient = None

    duration = int(payload.get('duration_minutes') or 0)
    location = payload.get('location', '')

    ContactLog.objects.create(patient=patient, other_patient=other_patient,
                              location=location, timestamp=timestamp,
                              duration_minutes=duration)
    return JsonResponse({'status': 'ok'})

# ---------- Reports ----------
@login_required
def generate_daily_report(request):
    import csv
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="daily_report.csv"'
    writer = csv.writer(response)
    writer.writerow(['type','patient_id','name','ward','mdr_positive','message','severity','ts'])
    today = timezone.now().date()
    for p in Patient.objects.filter(mdr_positive=True):
        writer.writerow(['MDR', p.patient_id, p.name, p.ward.name if p.ward else '', p.mdr_positive, '', '', ''])
    for a in Alert.objects.filter(created_on__date=today):
        writer.writerow(['ALERT', a.patient.patient_id, a.patient.name, a.patient.ward.name if a.patient.ward else '', a.patient.mdr_positive, a.message, a.severity, a.created_on])
    return response
