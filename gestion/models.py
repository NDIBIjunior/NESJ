from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone
from django.core.validators import MinValueValidator, MaxValueValidator
from django.db.models import Sum

class School(models.Model):
    name = models.CharField(max_length=255)
    address = models.TextField()
    phone = models.CharField(max_length=20)
    email = models.EmailField()
   # logo = models.ImageField(upload_to='school_logo/', null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return self.name

class Classroom(models.Model):
    LEVEL_CHOICES = [
        ('Maternelle', 'Maternelle'),
        ('Primaire', 'Primaire'),
        ('Collège', 'Collège'),
    ]
    
    name = models.CharField(max_length=100)
    level = models.CharField(max_length=50, choices=LEVEL_CHOICES)
    capacity = models.PositiveIntegerField()
    class_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    tutor = models.ForeignKey('Teacher', on_delete=models.SET_NULL, null=True, blank=True, related_name='tutored_class')
    
    
    def active_students(self):
        return self.students.filter(is_active=True)
    
    def __str__(self):

        return f"{self.level} {self.name}"

class Teacher(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    speciality = models.CharField(max_length=100)
    phone = models.CharField(max_length=20)
    hire_date = models.DateField()
    classes = models.ManyToManyField(Classroom, related_name='teachers')
    is_active = models.BooleanField(default=True)
    
    def __str__(self):
        return self.user.get_full_name()

class Student(models.Model):
    GENDER_CHOICES = [
        ('M', 'Masculin'),
        ('F', 'Féminin'),
    ]
    
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    gender = models.CharField(max_length=1, choices=GENDER_CHOICES)
    date_of_birth = models.DateField()
    place_of_birth = models.CharField(max_length=100)
    nationality = models.CharField(max_length=100)
    address = models.TextField()
    phone = models.CharField(max_length=20, null=True, blank=True)
    classroom = models.ForeignKey(Classroom, on_delete=models.CASCADE, related_name='students')
    enrollment_date = models.DateField(default=timezone.now)
    new_comer= models.BooleanField(default=False)
    repeater= models.BooleanField(default=False)
    
    # Tutor information
    father_name = models.CharField(max_length=100)
    mother_name = models.CharField(max_length=100)
    guardian_phone = models.CharField(max_length=20)
    guardian_email = models.EmailField(null=True, blank=True)

    is_active = models.BooleanField(default=True)
    is_enrolled = models.BooleanField(default=False)  # Indique si l'élève est inscrit pour l'année scolaire en cours

    def get_balance(self):
        """Calcule le solde total de l'élève"""
        total_due = PaymentPeriod.objects.filter(
            classroom=self.classroom
        ).aggregate(total=Sum('amount'))['total'] or 0
        
        total_paid = self.payments.aggregate(total=Sum('amount_paid'))['total'] or 0
        
        return total_due - total_paid
    
    def __str__(self):
        return f"{self.first_name} {self.last_name}"

class Subject(models.Model):
    name = models.CharField(max_length=100)
    coefficient = models.PositiveIntegerField(default=1)
    teacher = models.ForeignKey(Teacher, on_delete=models.SET_NULL, null=True, related_name='subjects')
    classroom = models.ForeignKey(Classroom, on_delete=models.CASCADE, related_name='subjects')
    
    def __str__(self):
        return self.name




class PaymentPeriod(models.Model):
    name = models.CharField(max_length=100)  # Tranche 1 CE2"
    start_date = models.DateField()
    end_date = models.DateField()
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    is_active = models.BooleanField(default=True)
    classroom = models.ForeignKey(Classroom, on_delete=models.CASCADE, related_name='payement_periods')
    

    def get_paid_amount(self, student):
        """Montant déjà payé pour cette période/tranche"""
        return Payment.objects.filter(
            payment_period=self,
            student=student
        ).aggregate(total=Sum('amount_paid'))['total'] or 0
    
    def is_fully_paid(self, student):
        """Vérifie si la période est entièrement payée"""
        return self.get_paid_amount(student) >= self.amount

    @property
    def display_name(self):
        return f"{self.name} ({self.start_date.strftime('%d/%m')} - {self.end_date.strftime('%d/%m/%Y')})"

    def __str__(self):
        return self.name

class Payment(models.Model):
    
    MODE_CHOICES = [
        ('cash', 'Espèces'),
        ('check', 'Chèque'),
        ('transfer', 'Virement'),
        ('mobile', 'Mobile Money'),
    ]
    
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='payments')
    payment_period = models.ForeignKey(
            PaymentPeriod,
            on_delete=models.CASCADE,
            null=True,
            blank=True
    )

    amount_paid = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    payment_date = models.DateField(null=True, blank=True)
    mode = models.CharField(max_length=20, choices=MODE_CHOICES, null=True, blank=True)
    receipt_number = models.CharField(max_length=50, null=True, blank=True)


    def save(self, *args, **kwargs):
        """Surcharge pour gérer les numéros de reçu automatiques"""
        if not self.receipt_number:
            date_str = timezone.now().strftime('%Y%m%d')
            last_payment = Payment.objects.filter(
                receipt_number__startswith=date_str
            ).order_by('-receipt_number').first()
            
            if last_payment:
                last_num = int(last_payment.receipt_number[9:])
                self.receipt_number = f"{date_str}-{last_num + 1:04d}"
            else:
                self.receipt_number = f"{date_str}-0001"
        
        super().save(*args, **kwargs)

    @property
    def balance(self):
        due = self.payment_period.amount if self.payment_period else 0
        return due - self.amount_paid
        
    
    def __str__(self):
        period = self.payment_period.name if self.payment_period else "Sans tranche"
        return f"{self.student} - {period}: {self.amount_paid}"


class ReportCard(models.Model):
    TERM_CHOICES = [
        (1, '1er Trimestre'),
        (2, '2ème Trimestre'),
        (3, '3ème Trimestre'),
    ]
    
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='report_cards')
    classroom = models.ForeignKey(Classroom, on_delete=models.CASCADE)
    term = models.PositiveIntegerField(choices=TERM_CHOICES)
    academic_year = models.CharField(max_length=10)  # Format: "2023-2024"
    date_created = models.DateField(auto_now_add=True)
    overall_average = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    rank = models.PositiveIntegerField(null=True, blank=True)
    appreciation = models.TextField(null=True, blank=True)
    
    def __str__(self):
        return f"Bulletin {self.get_term_display()} - {self.student}"

class ReportCardDetail(models.Model):
    report_card = models.ForeignKey(ReportCard, on_delete=models.CASCADE, related_name='details')
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE)
    average = models.DecimalField(max_digits=5, decimal_places=2, validators=[MinValueValidator(0), MaxValueValidator(20)])
    appreciation = models.TextField(null=True, blank=True)
    
    def __str__(self):
        return f"{self.report_card} - {self.subject}: {self.average}"
    

class GradingPeriod(models.Model):
    name = models.CharField(max_length=50)
    start_date = models.DateField()
    end_date = models.DateField()
    is_active = models.BooleanField(default=True)
    school_year = models.CharField(max_length=9)  # Format: 2023-2024
    
    def __str__(self):
        return f"{self.name} {self.school_year}"


class Grade(models.Model):
    GRADE_TYPES = [
        ('homework', 'Devoir'),
        ('test', 'Contrôle'),
        ('exam', 'Examen'),
    ]
    period_id = models.ForeignKey(GradingPeriod, on_delete=models.CASCADE, blank=True, null=True, related_name='grades')
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='grades')
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE)
    grade = models.DecimalField(max_digits=5, decimal_places=2, validators=[MinValueValidator(0), MaxValueValidator(20)])
    grade_type = models.CharField(max_length=20, choices=GRADE_TYPES, blank=True)
    date = models.DateField(default=timezone.now)
    coefficient = models.PositiveIntegerField(default=1)  # Coefficient pour cette note spécifique
    comment = models.CharField(max_length=25, blank=True)
    
    def __str__(self):
        return f"{self.student} - {self.subject}: {self.grade}"