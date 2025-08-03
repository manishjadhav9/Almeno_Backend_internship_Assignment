from decimal import Decimal
from datetime import datetime, date
from django.db.models import Sum, Count
from .models import Customer, Loan


class CreditScoreService:
    """Service for calculating credit scores and loan eligibility"""
    
    @staticmethod
    def calculate_credit_score(customer_id):
        """
        Calculate credit score based on:
        1. Past loans paid on time
        2. Number of loans taken in past
        3. Loan activity in current year
        4. Loan approved volume
        5. Current debt vs approved limit
        """
        try:
            customer = Customer.objects.get(customer_id=customer_id)
        except Customer.DoesNotExist:
            return 0
        
        # Check if current debt exceeds approved limit
        current_debt = customer.current_debt
        if current_debt > customer.approved_limit:
            return 0
        
        # Get all loans for the customer
        loans = Loan.objects.filter(customer=customer)
        
        if not loans.exists():
            return 50  # Default score for new customers
        
        # Calculate components
        total_loans = loans.count()
        completed_loans = loans.filter(status='COMPLETED').count()
        active_loans = loans.filter(status='ACTIVE').count()
        
        # Past loans paid on time (EMIs paid on time)
        total_emis_paid = sum(loan.emis_paid_on_time for loan in loans)
        total_emis_expected = sum(loan.tenure for loan in loans)
        on_time_payment_ratio = total_emis_paid / total_emis_expected if total_emis_expected > 0 else 0
        
        # Loan activity in current year
        current_year = datetime.now().year
        current_year_loans = loans.filter(start_date__year=current_year).count()
        
        # Loan approved volume (total loan amount)
        total_loan_volume = loans.aggregate(total=Sum('loan_amount'))['total'] or Decimal('0')
        
        # Calculate score components (0-100 scale)
        payment_score = min(40, on_time_payment_ratio * 40)  # Max 40 points
        history_score = min(20, (completed_loans / max(total_loans, 1)) * 20)  # Max 20 points
        activity_score = min(20, min(current_year_loans * 5, 20))  # Max 20 points
        volume_score = min(20, min(float(total_loan_volume) / 1000000, 20))  # Max 20 points
        
        total_score = payment_score + history_score + activity_score + volume_score
        
        # Penalize for active loans
        if active_loans > 0:
            total_score = total_score * (1 - (active_loans * 0.1))  # 10% penalty per active loan
        
        return max(0, min(100, round(total_score)))
    
    @staticmethod
    def check_loan_eligibility(customer_id, loan_amount, interest_rate, tenure):
        """
        Check loan eligibility based on credit score and business rules
        """
        credit_score = CreditScoreService.calculate_credit_score(customer_id)
        
        try:
            customer = Customer.objects.get(customer_id=customer_id)
        except Customer.DoesNotExist:
            return {
                'approval': False,
                'message': 'Customer not found'
            }
        
        # Calculate monthly installment for the new loan
        monthly_rate = float(interest_rate) / 100 / 12
        if monthly_rate == 0:
            new_loan_emi = float(loan_amount) / tenure
        else:
            new_loan_emi = float(loan_amount) * monthly_rate * (1 + monthly_rate)**tenure / ((1 + monthly_rate)**tenure - 1)
        
        # Get current monthly EMIs
        active_loans = Loan.objects.filter(customer=customer, status='ACTIVE')
        current_monthly_emis = sum(loan.monthly_repayment for loan in active_loans)
        
        # Check if total EMIs exceed 50% of monthly salary
        total_monthly_emis = float(current_monthly_emis) + new_loan_emi
        if total_monthly_emis > (float(customer.monthly_salary) * 0.5):
            return {
                'approval': False,
                'message': 'Total monthly EMIs exceed 50% of monthly salary'
            }
        
        # Determine approval based on credit score
        corrected_interest_rate = interest_rate
        
        if credit_score > 50:
            approval = True
        elif 30 < credit_score <= 50:
            if interest_rate > 12:
                approval = True
            else:
                approval = False
                corrected_interest_rate = 12
        elif 10 < credit_score <= 30:
            if interest_rate > 16:
                approval = True
            else:
                approval = False
                corrected_interest_rate = 16
        else:
            approval = False
            corrected_interest_rate = 16
        
        return {
            'customer_id': customer_id,
            'approval': approval,
            'interest_rate': interest_rate,
            'corrected_interest_rate': corrected_interest_rate,
            'tenure': tenure,
            'monthly_installment': round(new_loan_emi, 2),
            'credit_score': credit_score
        } 