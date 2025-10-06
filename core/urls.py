# from django.urls import path
# from . import views

# urlpatterns = [
#     path('', views.dashboard, name='dashboard'),
#     path('patients/', views.patients_list, name='patients_list'),
#     path('contacts/', views.contacts_list, name='contacts_list'),
#     path('alerts/', views.alerts_list, name='alerts_list'),
# ]
# core/urls.py
from django.urls import path
from . import views

app_name = 'core'

urlpatterns = [
    path('dashboard/', views.dashboard, name='dashboard'),
    path('patients/', views.patients_list, name='patients'),
    path('patients/add/', views.patient_add, name='patient_add'),
    path('patients/<int:pk>/edit/', views.patient_edit, name='patient_edit'),
    path('contacts/', views.contacts_list, name='contacts'),
    path('contacts/add/', views.contact_add, name='contact_add'),
    path('alerts/', views.alerts_list, name='alerts'),
    path('alerts/<int:pk>/ack/', views.acknowledge_alert, name='ack_alert'),
    path('import/patients/', views.import_patients_csv, name='import_patients'),
    path('report/daily/', views.generate_daily_report, name='generate_report'),
]
