from django.test import TestCase
from django.urls import reverse
from rest_framework.test import APITestCase
from rest_framework import status
from decimal import Decimal
from datetime import date

from .models import Customer, Loan
from .services import CreditScoreService


class CustomerModelTest(TestCase):
    def setUp(self):
        self.customer = Customer.objects.create(
            first_name="John",
            last_name="Doe",
            phone_number="9876543210",
            monthly_salary=Decimal('50000'),
            age=30
        )
    
    def test_customer_creation(self):
        self.assertEqual(self.customer.full_name, "John Doe")
        self.assertEqual(self.customer.approved_limit, Decimal('1800000'))  # 36 * 50000
    
    def test_approved_limit_calculation(self):
        # Test rounding to nearest lakh
        customer = Customer.objects.create(
            first_name="Jane",
            last_name="Smith",
            phone_number="9876543211",
            monthly_salary=Decimal('30000'),
            age=25
        )
        # 36 * 30000 = 1080000, should round to 1100000 (nearest lakh)
        self.assertEqual(customer.approved_limit, Decimal('1100000'))


class LoanModelTest(TestCase):
    def setUp(self):
        self.customer = Customer.objects.create(
            first_name="John",
            last_name="Doe",
            phone_number="9876543210",
            monthly_salary=Decimal('50000'),
            age=30
        )
        
        self.loan = Loan.objects.create(
            customer=self.customer,
            loan_amount=Decimal('100000'),
            tenure=24,
            interest_rate=Decimal('12.5'),
            start_date=date.today(),
            end_date=date(2025, 12, 31),
            status='ACTIVE'
        )
    
    def test_loan_creation(self):
        self.assertEqual(self.loan.customer, self.customer)
        self.assertEqual(self.loan.loan_amount, Decimal('100000'))
        self.assertEqual(self.loan.tenure, 24)
    
    def test_monthly_repayment_calculation(self):
        # Test EMI calculation
        self.assertGreater(self.loan.monthly_repayment, 0)
        self.assertLess(self.loan.monthly_repayment, self.loan.loan_amount)
    
    def test_repayments_left(self):
        self.assertEqual(self.loan.repayments_left, 24)  # No EMIs paid yet
        
        # Pay some EMIs
        self.loan.emis_paid_on_time = 5
        self.loan.save()
        self.assertEqual(self.loan.repayments_left, 19)


class CreditScoreServiceTest(TestCase):
    def setUp(self):
        self.customer = Customer.objects.create(
            first_name="John",
            last_name="Doe",
            phone_number="9876543210",
            monthly_salary=Decimal('50000'),
            age=30
        )
    
    def test_credit_score_new_customer(self):
        score = CreditScoreService.calculate_credit_score(self.customer.customer_id)
        self.assertEqual(score, 50)  # Default score for new customers
    
    def test_credit_score_with_loans(self):
        # Create a completed loan with good payment history
        loan = Loan.objects.create(
            customer=self.customer,
            loan_amount=Decimal('100000'),
            tenure=12,
            interest_rate=Decimal('10'),
            emis_paid_on_time=12,  # All EMIs paid on time
            start_date=date(2023, 1, 1),
            end_date=date(2023, 12, 31),
            status='COMPLETED'
        )
        
        score = CreditScoreService.calculate_credit_score(self.customer.customer_id)
        self.assertGreater(score, 50)  # Should have higher score
    
    def test_loan_eligibility(self):
        result = CreditScoreService.check_loan_eligibility(
            self.customer.customer_id,
            Decimal('100000'),
            Decimal('12.5'),
            24
        )
        
        self.assertIn('approval', result)
        self.assertIn('monthly_installment', result)
        self.assertIn('corrected_interest_rate', result)


class APITest(APITestCase):
    def setUp(self):
        self.customer = Customer.objects.create(
            first_name="John",
            last_name="Doe",
            phone_number="9876543210",
            monthly_salary=Decimal('50000'),
            age=30
        )
    
    def test_register_customer(self):
        url = reverse('register_customer')
        data = {
            'first_name': 'Jane',
            'last_name': 'Smith',
            'age': 25,
            'monthly_income': 40000,
            'phone_number': '9876543211'
        }
        
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertIn('customer_id', response.data)
        self.assertEqual(response.data['name'], 'Jane Smith')
    
    def test_check_eligibility(self):
        url = reverse('check_loan_eligibility')
        data = {
            'customer_id': self.customer.customer_id,
            'loan_amount': 100000,
            'interest_rate': 12.5,
            'tenure': 24
        }
        
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('approval', response.data)
        self.assertIn('monthly_installment', response.data)
    
    def test_view_customer_loans(self):
        url = reverse('view_customer_loans', args=[self.customer.customer_id])
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 0)  # No loans yet
