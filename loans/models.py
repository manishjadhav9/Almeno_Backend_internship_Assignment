from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator
import math


class Customer(models.Model):
    customer_id = models.AutoField(primary_key=True)
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    phone_number = models.CharField(max_length=15, unique=True)
    monthly_salary = models.DecimalField(max_digits=12, decimal_places=2)
    approved_limit = models.DecimalField(max_digits=12, decimal_places=2)
    current_debt = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    age = models.IntegerField(validators=[MinValueValidator(18), MaxValueValidator(100)])
    
    def __str__(self):
        return f"{self.first_name} {self.last_name} (ID: {self.customer_id})"
    
    @property
    def full_name(self):
        return f"{self.first_name} {self.last_name}"
    
    def calculate_approved_limit(self):
        """Calculate approved limit based on monthly salary"""
        # approved_limit = 36 * monthly_salary (rounded to nearest lakh)
        limit = float(self.monthly_salary) * 36
        # Round to nearest lakh (100000)
        return round(limit / 100000) * 100000
    
    def save(self, *args, **kwargs):
        if not self.approved_limit:
            self.approved_limit = self.calculate_approved_limit()
        super().save(*args, **kwargs)


class Loan(models.Model):
    LOAN_STATUS_CHOICES = [
        ('ACTIVE', 'Active'),
        ('COMPLETED', 'Completed'),
        ('DEFAULTED', 'Defaulted'),
    ]
    
    loan_id = models.AutoField(primary_key=True)
    customer = models.ForeignKey(Customer, on_delete=models.CASCADE, related_name='loans')
    loan_amount = models.DecimalField(max_digits=12, decimal_places=2)
    tenure = models.IntegerField(validators=[MinValueValidator(1), MaxValueValidator(120)])  # 1-120 months
    interest_rate = models.DecimalField(max_digits=5, decimal_places=2)  # e.g., 12.50%
    monthly_repayment = models.DecimalField(max_digits=12, decimal_places=2)
    emis_paid_on_time = models.IntegerField(default=0)
    start_date = models.DateField()
    end_date = models.DateField()
    status = models.CharField(max_length=20, choices=LOAN_STATUS_CHOICES, default='ACTIVE')
    
    def __str__(self):
        return f"Loan {self.loan_id} - {self.customer.full_name}"
    
    @property
    def repayments_left(self):
        """Calculate remaining EMIs"""
        if self.status == 'COMPLETED':
            return 0
        total_emis = self.tenure
        return max(0, total_emis - self.emis_paid_on_time)
    
    def calculate_monthly_repayment(self):
        """Calculate monthly repayment using compound interest formula"""
        if self.interest_rate == 0:
            return self.loan_amount / self.tenure
        
        # Monthly interest rate
        monthly_rate = float(self.interest_rate) / 100 / 12
        
        # EMI formula: P * r * (1 + r)^n / ((1 + r)^n - 1)
        principal = float(self.loan_amount)
        n = self.tenure
        
        if monthly_rate == 0:
            return principal / n
        
        emi = principal * monthly_rate * (1 + monthly_rate)**n / ((1 + monthly_rate)**n - 1)
        return round(emi, 2)
    
    def save(self, *args, **kwargs):
        if not self.monthly_repayment:
            self.monthly_repayment = self.calculate_monthly_repayment()
        super().save(*args, **kwargs)
