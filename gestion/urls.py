from django.urls import path
from . import views
urlpatterns = [
    path('dashboard/', views.dashboard, name="dashboard"),
    path('inscription/', views.inscription, name='inscription'),
    path('validation_inscription/', views.inscription_view, name='validation_inscription'),
    path('encaissement/', views.encaissement, name='encaissement'),
    path('pension/', views.pension_view, name='avance'),
    path('eleves/', views.eleves, name='eleves'),
    path('gestion_classes/', views.gestion_classes, name='gestion_classes'),
    path('search-students/', views.search_students, name='search_students'), 
    path('student-details/<int:student_id>/', views.student_details, name='student_details'),
    path('save_school/',views.save_school, name='save_school'),
    path('classroom/create/', views.create_classroom, name='create_classroom'),
    path('create/', views.create_classroom, name='create_classroom'),
    path('student_register/', views.student_register, name='student_register'),
    path('classrooms/list/', views.list_classrooms, name='list_classrooms'),
    path('api/students/', views.student_list_api, name='student_list_api'),
    path('api/payments/', views.PaymentAPIView.as_view(), name='payment_api'),
    path('reports/payments/', views.payment_report, name='payment_report'),

    # Urls de gestion des paiements par staut
    path('suivi_paiements/', views.pensions_view, name='suivi_paiements'),
    path('api/payment-stats/', views.payment_stats, name='payment_stats'),
    path('api/student-payment-summary/', views.StudentPaymentSummary.as_view(), name='student_payment_summary'),

    # Urls de gestion des notes et bulletins
    path('notes/', views.notes, name='notes'),
    path('api/subjects/', views.get_subjects, name='get_subjects'),
    path('api/save-grades/', views.save_grades, name='save_grades'),
    path('api/get-grades/', views.get_grades, name='get_grades'),
    path('api/generate-report-cards/', views.generate_report_cards, name='generate_report_cards'),
    path('api/report-card/<int:student_id>/<int:period_id>/', views.get_report_card, name='get_report_card'),

    #Urls de gestion des parametres
    path('parametres/', views.parametres, name='parametres'),

    path('api/payment-periods/', views.get_payment_periods, name='get_payment_periods'),

    #url de details des élèves
   path('student-details-scolaire/<int:student_id>/', views.student_details_scolaire, name='student_details'),
    path('student/<int:student_id>/certificate/', views.generate_certificate, name='generate_certificate'),
    #path('payments/<int:payment_id>/receipt/', views.generate_receipt, name='generate_receipt'),
]

