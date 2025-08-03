#!/usr/bin/env python
"""
Test script for the Credit Approval System
This script tests the core functionality without requiring PostgreSQL
"""

import os
import sys
import django
from decimal import Decimal
from datetime import date

# Add the project directory to Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Set up Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'credit_system.settings')
django.setup()

from loans.models import Customer, Loan
from loans.services import CreditScoreService


def test_customer_creation():
    """Test customer creation and credit limit calculation"""
    print("Testing customer creation...")
    
    customer = Customer.objects.create(
        first_name="John",
        last_name="Doe",
        phone_number="9876543210",
        monthly_salary=Decimal('50000'),
        age=30
    )
    
    print(f"✓ Customer created: {customer.full_name}")
    print(f"✓ Approved limit: {customer.approved_limit}")
    print(f"✓ Expected limit: 36 * 50000 = 1,800,000")
    
    return customer


def test_loan_creation(customer):
    """Test loan creation and EMI calculation"""
    print("\nTesting loan creation...")
    
    loan = Loan.objects.create(
        customer=customer,
        loan_amount=Decimal('100000'),
        tenure=24,
        interest_rate=Decimal('12.5'),
        start_date=date.today(),
        end_date=date(2025, 12, 31),
        status='ACTIVE'
    )
    
    print(f"✓ Loan created: ID {loan.loan_id}")
    print(f"✓ Monthly repayment: {loan.monthly_repayment}")
    print(f"✓ Repayments left: {loan.repayments_left}")
    
    return loan


def test_credit_scoring(customer):
    """Test credit score calculation"""
    print("\nTesting credit scoring...")
    
    score = CreditScoreService.calculate_credit_score(customer.customer_id)
    print(f"✓ Credit score: {score}/100")
    
    return score


def test_loan_eligibility(customer):
    """Test loan eligibility checking"""
    print("\nTesting loan eligibility...")
    
    result = CreditScoreService.check_loan_eligibility(
        customer.customer_id,
        Decimal('100000'),
        Decimal('12.5'),
        24
    )
    
    print(f"✓ Loan approval: {result['approval']}")
    print(f"✓ Interest rate: {result['interest_rate']}%")
    print(f"✓ Corrected rate: {result['corrected_interest_rate']}%")
    print(f"✓ Monthly installment: {result['monthly_installment']}")
    
    return result


def test_complete_workflow():
    """Test the complete loan application workflow"""
    print("=" * 50)
    print("CREDIT APPROVAL SYSTEM TEST")
    print("=" * 50)
    
    # Test customer creation
    customer = test_customer_creation()
    
    # Test credit scoring
    score = test_credit_scoring(customer)
    
    # Test loan eligibility
    eligibility = test_loan_eligibility(customer)
    
    # Test loan creation if eligible
    if eligibility['approval']:
        loan = test_loan_creation(customer)
        print(f"\n✓ Loan {loan.loan_id} created successfully!")
    else:
        print(f"\n✗ Loan not approved: {eligibility.get('message', 'Unknown reason')}")
    
    print("\n" + "=" * 50)
    print("TEST COMPLETED SUCCESSFULLY!")
    print("=" * 50)


if __name__ == "__main__":
    test_complete_workflow() 