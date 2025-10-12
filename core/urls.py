# core/urls.py
from django.urls import path
from . import views

app_name = 'core'
urlpatterns = [
    path('', views.dashboard_redirect, name='dashboard_redirect'),
    path('dashboard/unified/', views.unified_dashboard, name='unified_dashboard'),
    path('dashboard/admin/', views.admin_dashboard, name='admin_dashboard'),
    path('dashboard/doctor/', views.doctor_dashboard, name='doctor_dashboard'),
    path('dashboard/lab/', views.lab_dashboard, name='lab_dashboard'),

    path('patients/', views.patients_list, name='patients'),
    path('patients/add/', views.patient_add, name='patient_add'),
    path('patients/<int:pk>/edit/', views.patient_edit, name='patient_edit'),

    path('contacts/', views.contacts_list, name='contacts'),
    path('contacts/add/', views.contact_add, name='contact_add'),

    path('tests/', views.test_results, name='test_results'),
    path('tests/add/', views.testresult_add, name='testresult_add'),

    path('alerts/', views.alerts_list, name='alerts'),
    path('alerts/<int:pk>/ack/', views.acknowledge_alert, name='ack_alert'),

    path('api/ingest_event/', views.api_ingest_event, name='api_ingest_event'),

    path('report/daily/', views.generate_daily_report, name='generate_report'),
]
