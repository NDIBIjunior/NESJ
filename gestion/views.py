from django.shortcuts import render
from .models import School, Student, Subject, GradingPeriod, Grade, ReportCard, Classroom, Teacher,Payment,PaymentPeriod
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views import View
from datetime import date
from django.db import transaction
from django.utils import timezone
from django.db.models.functions import Coalesce 
from django.views.decorators.csrf import csrf_exempt
from django.db.models import Avg, Sum, F, ExpressionWrapper, DecimalField, Count, Case, When, Value, FloatField, CharField, Q
import json
from django.shortcuts import render, get_object_or_404
from django.http import JsonResponse, HttpResponse
from django.template.loader import render_to_string
from xhtml2pdf import pisa
import io
from io import BytesIO
from decimal import Decimal

def dashboard(request):
    students = Student.objects.all()
    classrooms = Classroom.objects.all()
    payment_periods = PaymentPeriod.objects.filter(is_active=True)
    classrooms = Classroom.objects.all()
    return render(request, 'index.html',{'students':students, 'classrooms':classrooms,'payment_periods': payment_periods,
        'classrooms': classrooms,})
def inscription(request):
    classrooms = Classroom.objects.all()
    return render(request, 'inscription.html', {'classrooms': classrooms})

def encaissement(request):
    classrooms = Classroom.objects.all()
    return render(request, 'encaissement.html', {'classrooms': classrooms})

def gestion_classes(request):
    return render(request, 'gestion_classes.html')

def eleves(request):
    students = Student.objects.all()
    classrooms = Classroom.objects.all()
    return render(request, 'eleves.html', {'students': students, 'classrooms': classrooms})

def save_school(request):
    if request.method== 'POST':
        name = request.POST.get('name')
        adress = request.POST.get('adress')
        phone = request.POST.get('phone')
        email = request.POST.get('email')
       # logo = request.POST.get('logo')

        school = School(
            name=name,
            address=adress,
            phone=phone,
            email=email
        )
        school.save()
        return render(request, 'dashboard.html')

def student_register(request):
    if request.method == 'POST':
        try:
            # Correction des noms de champs
            classroom = Classroom.objects.get(id=request.POST.get('class_id'))
            
            student = Student(
                classroom=classroom,
                # Correction des noms de champs
                first_name=request.POST.get('firstname'),
                last_name=request.POST.get('lastname'),
                gender=request.POST.get('sexe'),
                date_of_birth=request.POST.get('date'),
                place_of_birth=request.POST.get('place_of_birth'),
                nationality=request.POST.get('nationality'),
                address=request.POST.get('adress'),  # Note: adress avec un seul 'd'
                # Les champs suivants ne sont pas dans le formulaire
                # phone=request.POST.get('phone'),
                # guardian_email=request.POST.get('email'),
                enrollment_date=date.today(),
                father_name=request.POST.get('father_name'),
                mother_name=request.POST.get('mother_name'),
                guardian_phone=request.POST.get('guardian_phone'),
                # Conversion des valeurs booléennes
                new_comer=request.POST.get('student_status') == 'True',
                repeater=request.POST.get('student_redoublement') == 'True'
            )
            student.save()
            
            return JsonResponse({
                'success': True,
                'message': 'Élève enregistré avec succès'
            })
        
        except Classroom.DoesNotExist:
            return JsonResponse({
                'success': False,
                'error': 'Classe non trouvée'
            }, status=400)
            
        except Exception as e:
            return JsonResponse({
                'success': False,
                'error': str(e)
            }, status=400)
    
    return JsonResponse({
        'success': False,
        'error': 'Méthode non autorisée'
    }, status=405)

    
def search_students(request):
    search_term = request.GET.get('search', '')
    class_id = request.GET.get('class_id', '')
    
    # Filtrer par classe si spécifiée
    if class_id:
        students = Student.objects.filter(classroom_id=class_id)
    else:
        students = Student.objects.all()
    
    # Filtrer par terme de recherche
    if search_term:
        students = students.filter(
            Q(first_name__icontains=search_term) | 
            Q(last_name__icontains=search_term) 
            
        )
    
    # Limiter les résultats pour éviter une trop grande charge
    students = students[:10]
    
    # Préparer les données pour la réponse JSON
    results = []
    for student in students:
        results.append({
            'id': student.id,
            'full_name': student.first_name +" "+ student.last_name,
            'matricule': student.id,
            'classroom': student.classroom.name if student.classroom else '',
            'initials': ''.join([name[0] for name in student.first_name.split()[:2]]).upper()
        })
    
    return JsonResponse({'students': results})

def student_details_scolaire(request, student_id):
    # Récupérer l'élève ou retourner une erreur 404
    student = get_object_or_404(Student, id=student_id)
    
    # Récupérer les paiements de l'élève
    payments = Payment.objects.filter(student=student).order_by('-payment_date')
    
    # Calculer le solde total
    total_paid = sum(p.amount_paid for p in payments)
    total_due = student.classroom.class_amount if student.classroom else 0
    balance = total_due - total_paid
    
    # Préparer les données pour le template
    context = {
        'student': student,
        'payments': payments,
        'total_paid': total_paid,
        'total_due': total_due,
        'balance': balance,
        'payment_count': payments.count(),
        'modes': dict(Payment.MODE_CHOICES)
    }
    
    return render(request, 'student_details.html', context)

def student_details(request, student_id):
    try:
        student = Student.objects.get(id=student_id)
        # Correction: utiliser filter() au lieu de get() pour récupérer plusieurs paiements
        payments = Payment.objects.filter(student=student).order_by('-payment_date')
        
        # Préparer les données des paiements
        payments_data = []
        for payment in payments:
            payments_data.append({
                'date': payment.payment_date.strftime('%d/%m/%Y'),
                'type': payment.payment_period.name if payment.payment_period else 'Autre',
                'amount': payment.amount_paid,
                'method': modes.get(payment.mode, 'Autre') if payment.mode else 'Non spécifié',
                'status': 'Payé',  # Vous pourriez avoir un champ spécifique pour le statut
                'cashier': 'Mélanie Assako'
            })
        
        # Calculer le solde total
        balance = sum(payment.amount_paid for payment in payments) - student.classroom.class_amount
        
        data = {
            'student': {
                'id': student.id,
                'full_name': f"{student.first_name} {student.last_name}",
                'matricule': student.id,  # À remplacer par un vrai matricule si disponible
                'father_name': f"Mr {student.father_name}",
                'mother_name': f"Mme {student.mother_name}",
                'classroom': student.classroom.name if student.classroom else '',
                'balance': balance,
                'guardian_phone': student.guardian_phone,
            },
            'payments': payments_data  # Correction: 'payments' au lieu de 'payements'
        }
        return JsonResponse(data)
    except Student.DoesNotExist:
        return JsonResponse({'error': 'Élève non trouvé'}, status=404)


def generate_certificate(request, student_id):
    student = Student.objects.get(id=student_id)
    
    context = {
        'student': student,
        'current_date': timezone.now().strftime('%d/%m/%Y'),
        'school_year': '2023/2024',  # À adapter selon votre logique
        'school_name': 'Établissement Scolaire NES-J',
        'school_address': '123 Avenue de l\'Éducation, Ville',
        'school_phone': '+XXX XX XX XX XX',
        'school_email': 'contact@nesj.edu',
    }
    
    html_string = render_to_string('certificate_template.html', context)
    
    result = BytesIO()
    pdf = pisa.CreatePDF(BytesIO(html_string.encode('UTF-8')), result)
    
    if not pdf.err:
        response = HttpResponse(result.getvalue(), content_type='application/pdf')
        filename = f"certificat_scolarite_{student.last_name}_{student.first_name}.pdf"
        response['Content-Disposition'] = f'attachment; filename="{filename}"'
        return response
    
    return HttpResponse('Erreur lors de la génération du PDF', status=500)


def inscription_view(request):
    student_id = request.GET.get('student_id')
    if not student_id:
        return JsonResponse({'error': 'ID d\'élève manquant'}, status=400)
    
    student = Student.objects.filter(id=student_id).first()
    if not student:
        return JsonResponse({'error': 'Élève non trouvé'}, status=404)
    if student.is_enrolled:
        return JsonResponse({'error': 'L\'élève est déjà inscrit'}, status=400)
    else:
        student.is_enrolled = True
        student.save()
    # Marquer l'inscription comme validée
    return JsonResponse({'status': 'success', 'message': 'Inscription validée'})

def pension_view(request):
    # Récupérer les paramètres
    student_id = request.GET.get('student_id')
    amount = request.GET.get('amount')
    period_id = request.GET.get('period_id')
    class_name = request.GET.get('class_name')
    
    # Validation des paramètres
    if not all([student_id, amount, period_id, class_name]):
        return JsonResponse({'success': False, 'error': 'Paramètres manquants'}, status=400)
    
    try:
        # Convertir les valeurs
        amount = float(amount)
        period_id = int(period_id)
        
        # Vérifier le montant
        if amount <= 0:
            return JsonResponse({'success': False, 'error': 'Le montant doit être positif'}, status=400)
    
    except (ValueError, TypeError):
        return JsonResponse({'success': False, 'error': 'Paramètres invalides'}, status=400)
    
    # Récupérer les objets
    try:
        student = Student.objects.get(id=student_id)
        period = PaymentPeriod.objects.get(id=period_id)
        classroom = Classroom.objects.get(name=class_name)
        
        # Vérifier que l'élève est inscrit
        if not student.is_enrolled:
            return JsonResponse({'success': False, 'error': "L'élève n'est pas inscrit pour l'année scolaire en cours"}, status=400)
            
    except Student.DoesNotExist:
        return JsonResponse({'success': False, 'error': 'Élève non trouvé'}, status=404)
    except PaymentPeriod.DoesNotExist:
        return JsonResponse({'success': False, 'error': 'Période de paiement non trouvée'}, status=404)
    except Classroom.DoesNotExist:
        return JsonResponse({'success': False, 'error': 'Classe non trouvée'}, status=404)
    
    # Calculer le total déjà payé pour cette période
    existing_payments = Payment.objects.filter(student=student, payment_period=period)
    total_paid = sum(p.amount_paid for p in existing_payments)
    
    # Calculer le montant restant pour cette période
    remaining = period.amount - total_paid
    
    # Utiliser une transaction pour garantir l'intégrité des données
    with transaction.atomic():
        # Cas 1: Le paiement dépasse le montant restant
        if amount > remaining:
            # Enregistrer le paiement pour couvrir le restant
            Payment.objects.create(
                student=student,
                payment_period=period,
                amount_paid=remaining,
                payment_date=timezone.now().date()
            )
            
            # Trouver la prochaine période
            next_period = PaymentPeriod.objects.filter(
                classroom=classroom,
                start_date__gt=period.start_date
            ).order_by('start_date').first()
            
            surplus = int(amount) - remaining
            
            if next_period:
                # Enregistrer le surplus sur la prochaine période
                Payment.objects.create(
                    student=student,
                    payment_period=next_period,
                    amount_paid=surplus,
                    payment_date=timezone.now().date()
                )
                return JsonResponse({
                    'success': True,
                    'message': f"Paiement enregistré! {remaining} FCFA pour {period.name}, "
                               f"et {surplus} FCFA reporté sur {next_period.name}"
                })
            else:
                # Si aucune période suivante n'existe, enregistrer tout sur la période actuelle
                Payment.objects.create(
                    student=student,
                    payment_period=period,
                    amount_paid=amount,
                    payment_date=timezone.now().date()
                )
                return JsonResponse({
                    'success': True,
                    'message': f"Paiement complet de {amount} FCFA enregistré pour {period.name} "
                               "(aucune période suivante disponible)"
                })
        
        # Cas 2: Le paiement couvre exactement ou partiellement la période
        else:
            Payment.objects.create(
                student=student,
                payment_period=period,
                amount_paid=amount,
                payment_date=timezone.now().date()
            )
            
            new_total = total_paid + amount
            if new_total < period.amount:
                return JsonResponse({
                    'success': True,
                    'message': f"Paiement de {amount} FCFA enregistré pour {period.name}. "
                               f"Reste à payer: {float(period.amount) - new_total} FCFA"
                })
            else:
                return JsonResponse({
                    'success': True,
                    'message': f"Paiement complet de {amount} FCFA enregistré! "
                               f"La période {period.name} est maintenant réglée."
                })


def get_payment_periods(request):
    class_id = request.GET.get('class_id')
    if class_id:
        periods = PaymentPeriod.objects.filter(classroom_id=class_id, is_active=True).values('id', 'name', 'amount')
        return JsonResponse(list(periods), safe=False)
    return JsonResponse([], safe=False)



# Vues pour la gestion des statut de paiements et impression des listes par classe

def pensions_view(request):
    classrooms = Classroom.objects.all()
    tranches = PaymentPeriod.objects.all()
    return render(request, 'pension.html', {
        'classrooms': classrooms,
        'tranches': tranches,
        'today': timezone.now().date()
    })


def _base_queryset_for_payments(class_id, tranche_id):
    """
    Construit le queryset des élèves + annotations total_due / total_paid
    en tenant compte des filtres classe/tranche.
    """
    students = Student.objects.select_related('classroom').all()

    # Filtre classe (si pas de tranche spécifique)
    if class_id != 'all' and tranche_id == 'all':
        students = students.filter(classroom_id=class_id)

    # Si tranche spécifique -> on restreint aux élèves de la classe de la tranche
    tranche_obj = None
    if tranche_id != 'all':
        tranche_obj = PaymentPeriod.objects.filter(id=tranche_id).select_related('classroom').first()
        if tranche_obj is None:
            # aucune tranche trouvée -> renvoi queryset vide
            return students.none(), None
        # restreindre à la classe de cette tranche (même si class_id=all)
        students = students.filter(classroom_id=tranche_obj.classroom_id)

    # Annotations selon tranche ou non
    if tranche_obj:
        # cas "tranche" -> due = montant de la tranche, paid = somme sur cette tranche
        due_value = tranche_obj.amount
        students = students.annotate(
            total_due=Value(due_value, output_field=DecimalField(max_digits=10, decimal_places=2)),
            total_paid=Coalesce(
                Sum(
                    'payments__amount_paid',
                    filter=Q(payments__payment_period_id=tranche_obj.id),
                    output_field=DecimalField(max_digits=10, decimal_places=2)
                ),
                Decimal('0')
            ),
        )
    else:
        # cas "toutes tranches" -> due = somme de toutes les tranches de la classe, paid = tous paiements
        # Attention: related_name sur PaymentPeriod = 'payement_periods'
        students = students.annotate(
            total_due=Coalesce(
                Sum('classroom__payement_periods__amount', output_field=DecimalField(max_digits=10, decimal_places=2)),
                Decimal('0')
            ),
            total_paid=Coalesce(
                Sum('payments__amount_paid', output_field=DecimalField(max_digits=10, decimal_places=2)),
                Decimal('0')
            ),
        )

    # balance + status
    students = students.annotate(
        balance=ExpressionWrapper(
            F('total_due') - F('total_paid'),
            output_field=DecimalField(max_digits=10, decimal_places=2)
        ),
        payment_status=Case(
            When(total_paid=Decimal('0'), then=Value('unpaid')),
            When(balance__lte=Decimal('0'), then=Value('paid')),
            default=Value('partial'),
            output_field=CharField()
        )
    )

    return students, tranche_obj


def payment_stats(request):
    class_id = request.GET.get('class_id', 'all')
    status = request.GET.get('status', 'all')
    tranche_id = request.GET.get('tranche', 'all')

    students, tranche_obj = _base_queryset_for_payments(class_id, tranche_id)

    if status != 'all':
        students = students.filter(payment_status=status)

    total_students = students.count()
    paid_students = students.filter(payment_status='paid').count()
    unpaid_students = students.filter(payment_status='unpaid').count()
    total_due = students.aggregate(total=Coalesce(Sum('total_due'), Decimal('0')))['total']

    return JsonResponse({
        'total_students': total_students,
        'paid_students': paid_students,
        'unpaid_students': unpaid_students,
        'total_amount': float(total_due or Decimal('0'))
    })


class StudentPaymentSummary(View):
    def get(self, request):
        search = request.GET.get('search', '')
        class_id = request.GET.get('class_id', 'all')
        status = request.GET.get('status', 'all')
        tranche_id = request.GET.get('tranche', 'all')
        page = int(request.GET.get('page', 1))
        per_page = int(request.GET.get('per_page', 10))

        students, tranche_obj = _base_queryset_for_payments(class_id, tranche_id)

        if search:
            students = students.filter(
                Q(first_name__icontains=search) |
                Q(last_name__icontains=search) |
                Q(id__icontains=search)
            )

        if status != 'all':
            students = students.filter(payment_status=status)

        paginator = Paginator(students.order_by('last_name', 'first_name', 'id'), per_page)
        try:
            page_obj = paginator.page(page)
        except EmptyPage:
            page_obj = paginator.page(paginator.num_pages)

        data = []
        for student in page_obj.object_list:
            last_payment = Payment.objects.filter(student=student).order_by('-payment_date', '-id').first()
            data.append({
                'id': student.id,
                'matricule': student.id,
                'full_name': f"{student.first_name} {student.last_name}",
                'classroom': student.classroom.name if student.classroom else 'Non assigné',
                'total_due': float(student.total_due or Decimal('0')),
                'total_paid': float(student.total_paid or Decimal('0')),
                'balance': float(student.balance or Decimal('0')),
                'status': student.payment_status,
                'last_payment': last_payment.payment_date.strftime('%d/%m/%Y') if last_payment and last_payment.payment_date else '-'
            })

        return JsonResponse({
            'students': data,
            'total': paginator.count,
            'page': page_obj.number,
            'num_pages': paginator.num_pages
        })










# GESTION DES NOTES ET DES BULLETINS
def notes(request):
    classrooms = Classroom.objects.all()
    periods = GradingPeriod.objects.filter(is_active=True)
    return render(request, 'notes.html', {
        'classrooms': classrooms,
        'periods': periods
    })


def get_subjects(request):
    class_id = request.GET.get('class_id')
    if class_id:
        subjects = Subject.objects.filter(classroom_id=class_id).values('id', 'name', 'coefficient')
        return JsonResponse(list(subjects), safe=False)
    return JsonResponse([], safe=False)

@csrf_exempt
def save_grades(request):
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            period_id = data.get('period_id')
            subject_id = data.get('subject_id')
            grades = data.get('grades', [])

            period = GradingPeriod.objects.get(id=period_id)
            subject = Subject.objects.get(id=subject_id)
            
            # Enregistrer les notes
            for grade_data in grades:
                student_id = grade_data.get('student_id')
                score = grade_data.get('score')
                comment = grade_data.get('comment', '')
                
                if student_id and score:
                    Grade.objects.update_or_create(
                        student_id=student_id,
                        subject=subject,
                        period_id=period,
                        defaults={'grade': score}
                    )
            
            return JsonResponse({'success': True, 'message': 'Notes enregistrées avec succès'})
        
        except Exception as e:
            return JsonResponse({'success': False, 'error': str(e)})
    
    return JsonResponse({'success': False, 'error': 'Méthode non autorisée'})

def get_grades(request):
    class_id = request.GET.get('class_id')
    period_id = request.GET.get('period_id')
    subject_id = request.GET.get('subject_id')
    
    if not all([class_id, period_id, subject_id]):
        return JsonResponse({'error': 'Paramètres manquants'}, status=400)
    
    students = Student.objects.filter(classroom_id=class_id)
    grades = Grade.objects.filter(
        period_id=period_id,
        subject_id=subject_id,
        student__in=students
    ).select_related('student')
    
    grade_list = []
    for student in students:
        grade_obj = grades.filter(student=student).first()
        grade_list.append({
            'student_id': student.id,
            'student_name': f"{student.first_name} {student.last_name}",
            'score': float(grade_obj.grade) if grade_obj else None,
            'comment': grade_obj.coefficient if grade_obj else ''
        })
    
    return JsonResponse({'grades': grade_list})

def generate_report_cards(request):
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            class_id = data.get('class_id')
            period_id = data.get('period_id')
            
            period = GradingPeriod.objects.get(id=period_id)
            students = Student.objects.filter(classroom_id=class_id)
            subjects = Subject.objects.filter(classroom_id=class_id)
            
            for student in students:
                # Calculer la moyenne générale
                grades = Grade.objects.filter(
                    student=student,
                    period_id=period,
                    subject__in=subjects
                ).annotate(
                    weighted_score=ExpressionWrapper(
                        F('grade') * F('subject__coefficient'),
                        output_field=DecimalField()
                    )
                )
                
                if grades.exists():
                    total_coefficient = subjects.aggregate(total=Sum('coefficient'))['total'] or 0
                    total_weighted = grades.aggregate(total=Sum('weighted_score'))['total'] or 0
                    
                    if total_coefficient > 0:
                        overall_average = total_weighted / total_coefficient
                        
                        # Calculer le rang dans la classe
                        averages = []
                        for s in students:
                            s_grades = Grade.objects.filter(
                                student=s,
                                period_id=period,
                                subject__in=subjects
                            ).annotate(
                                weighted_score=ExpressionWrapper(
                                    F('grade') * F('subject__coefficient'),
                                    output_field=DecimalField()
                                )
                            )
                            
                            if s_grades.exists():
                                s_total_weighted = s_grades.aggregate(total=Sum('weighted_score'))['total'] or 0
                                s_average = s_total_weighted / total_coefficient
                                averages.append((s.id, float(s_average)))
                        
                        # Trier par moyenne décroissante
                        averages.sort(key=lambda x: x[1], reverse=True)
                        class_rank = next((i+1 for i, (s_id, avg) in enumerate(averages) if s_id == student.id), 0)
                        
                        # Créer ou mettre à jour le bulletin
                        ReportCard.objects.update_or_create(
                            classroom_id=class_id,
                            student=student,
                            term=period.id,
                            defaults={
                                'overall_average': overall_average,
                                'rank': class_rank,
                                'appreciation': f"Bulletin généré le {timezone.now().strftime('%d/%m/%Y')}"
                            }
                        )
            
            return JsonResponse({'success': True, 'message': 'Bulletins générés avec succès'})
        
        except Exception as e:
            return JsonResponse({'success': False, 'error': str(e)})
    
    return JsonResponse({'success': False, 'error': 'Méthode non autorisée'})

def get_report_card(request, student_id, period_id):
    try:
        report_card = ReportCard.objects.get(student_id=student_id, term=period_id)
        grades = Grade.objects.filter(student_id=student_id, period_id=period_id).select_related('subject')
        
        grades_data = []
        for grade in grades:
            grades_data.append({
                'subject': grade.subject.name,
                'coefficient': float(grade.subject.coefficient),
                'score': float(grade.grade),
                'comment': grade.comment
            })
        
        return JsonResponse({
            'student': {
                'name': f"{report_card.student.first_name} {report_card.student.last_name}",
                'classroom': report_card.student.classroom.name if report_card.student.classroom else 'Non assigné'
            },
            'period': report_card.term,
            'overall_average': float(report_card.overall_average),
            'class_rank': report_card.rank,
            'general_comment': report_card.appreciation,
            'grades': grades_data
        })
    
    except ReportCard.DoesNotExist:
        return JsonResponse({'error': 'Bulletin non trouvé'}, status=404)






# =========== GESTION DES PARAMETRES ================


def parametres(request):

    return render(request, 'parametres.html')













from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from .models import Classroom

@csrf_exempt  # Doit décorer la fonction
def create_classroom(request):
    if request.method == 'POST':
        name = request.POST.get('name')
        level = request.POST.get('level')
        capacity = request.POST.get('capacity')
        amount = request.POST.get('amount')

        if Classroom.objects.filter(name=name).exists():
            return JsonResponse({
                'success': False, 
                'error': 'Une classe existe deja avec ce nom !'
            }, status=400)  # Ajout du status code

        if not name or not level or not capacity:
            return JsonResponse({
                'success': False, 
                'error': 'Tous les champs obligatoires doivent être remplis'
            }, status=400)  # Ajout du status code
        
        try:
            capacity = int(capacity)
        except ValueError:
            return JsonResponse({
                'success': False,
                'error': 'La capacité doit être un nombre valide'
            }, status=400)
        
        try:
            classroom = Classroom(
                name=name,
                level=level,
                capacity=capacity,
                class_amount=amount
            )
            classroom.save()
            
            return JsonResponse({'success': True})
        
        except Exception as e:
            return JsonResponse({
                'success': False, 
                'error': f'Erreur serveur: {str(e)}'
            }, status=500)
    
    return JsonResponse({
        'success': False,
        'error': 'Méthode non autorisée'
    }, status=405)

from django.db.models import Count, F, ExpressionWrapper, FloatField
from django.db.models import Case, When, Value
from django.http import JsonResponse

def list_classrooms(request):
    classrooms = Classroom.objects.annotate(
        student_count=Count('students')
    ).annotate(
        occupation_rate=Case(
            # Gérer le cas où la capacité est 0 pour éviter DivisionByZero
            When(capacity=0, then=Value(0.0)),
            # Calculer le taux d'occupation : (nombre_étudiants / capacité) * 100
            default=ExpressionWrapper(
                F('student_count') * 100.0 / F('capacity'), 
                output_field=FloatField()
            ),
            output_field=FloatField()
        )
    ).values(
        'id', 
        'name', 
        'level',
        'capacity',
        'student_count',
        'occupation_rate'  # Ajout du nouveau champ calculé
    )
    
    return JsonResponse(list(classrooms), safe=False)

    # views.py
from django.core.paginator import Paginator
from django.http import JsonResponse
from .models import Student

def student_list_api(request):
    try:
        # Récupérer les paramètres avec des valeurs par défaut sûres
        search_term = request.GET.get('search', '')
        class_id = request.GET.get('class_id', 'all')
        page = int(request.GET.get('page', 1))
        per_page = int(request.GET.get('per_page', 10))
        
        # Filtrer les élèves
        students = Student.objects.select_related('classroom').all()
        
        if search_term:
            students = students.filter(
                Q(first_name__icontains=search_term) |
                Q(last_name__icontains=search_term) |
                Q(id__icontains=search_term)
            )
        
        if class_id != 'all':
            students = students.filter(classroom_id=class_id)
        
        # Pagination avec gestion des erreurs
        paginator = Paginator(students, per_page)
        
        try:
            page_obj = paginator.page(page)
        except EmptyPage:
            page_obj = paginator.page(paginator.num_pages)
        
        # Préparer les données
        students_data = []
        for student in page_obj.object_list:
            students_data.append({
                'id': student.id,
                'first_name': student.first_name,
                'last_name': student.last_name,
                'classroom': {
                    'id': student.classroom.id if student.classroom else None,
                    'name': student.classroom.name if student.classroom else 'Non assigné'
                },
                'date_of_birth': student.date_of_birth.strftime('%Y-%m-%d') if student.date_of_birth else None,
                'guardian_phone': student.guardian_phone or ''
            })
        
        return JsonResponse({
            'success': True,
            'total': paginator.count,
            'page': page_obj.number,
            'num_pages': paginator.num_pages,
            'students': students_data
        })
    
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': str(e)
        }, status=500)

def payment_report(request):
    # Récupérer les paramètres de filtrage
    period_id = request.GET.get('period')
    status = request.GET.get('status')
    class_id = request.GET.get('class_id')
    
    # Appliquer les filtres
    payments = Payment.objects.select_related('student', 'period', 'student__classroom')
    
    if period_id and period_id != 'all':
        payments = payments.filter(period_id=period_id)
    
    if status and status != 'all':
        payments = payments.filter(status=status)
    
    if class_id and class_id != 'all':
        payments = payments.filter(student__classroom_id=class_id)
    
    context = {
        'payments': payments,
        'period': PaymentPeriod.objects.filter(id=period_id).first() if period_id != 'all' else None,
        'status': status if status != 'all' else None,
        'classroom': Classroom.objects.filter(id=class_id).first() if class_id != 'all' else None,
    }
    
    return render(request, 'report.html', context)


from django.db.models import F, ExpressionWrapper, DecimalField, CharField, Case, When, Value
from django.db.models.functions import Concat
from django.views import View
from django.http import JsonResponse
from .models import Payment, Student, Classroom

class PaymentAPIView(View):
    def get(self, request):
        # Récupérer les paramètres
        period_id = request.GET.get('period')
        status = request.GET.get('status')
        class_id = request.GET.get('class_id')
        
        # Construire le queryset
        payments = Payment.objects.annotate(
            balance=ExpressionWrapper(
                F('amount_due') - F('amount_paid'),
                output_field=DecimalField(max_digits=10, decimal_places=2)
            ),
            student_name=Concat(
                'student__first_name', Value(' '), 'student__last_name',
                output_field=CharField()
            ),
            classroom_name=F('student__classroom__name'),
            status_class=Case(
                When(status='paid', then=Value('paid')),
                When(status='pending', then=Value('pending')),
                When(status='overdue', then=Value('overdue')),
                default=Value(''),
                output_field=CharField()
            )
        ).select_related('student', 'student__classroom')
        
        # Appliquer les filtres
        if period_id and period_id != 'all':
            payments = payments.filter(period_id=period_id)
        
        if status and status != 'all':
            payments = payments.filter(status=status)
        
        if class_id and class_id != 'all':
            payments = payments.filter(student__classroom_id=class_id)
        
        # Préparer les données pour le JSON
        data = []
        for payment in payments:
            data.append({
                'student_name': payment.student_name,
                'classroom': payment.classroom_name or "Non assigné",
                'amount_due': float(payment.amount_due),
                'amount_paid': float(payment.amount_paid),
                'balance': float(payment.balance),
                'last_payment': payment.date.strftime('%d/%m/%Y') if payment.date else "-",
                'status_display': payment.get_status_display(),
                'status_class': payment.status_class
            })
        
        return JsonResponse(data, safe=False)