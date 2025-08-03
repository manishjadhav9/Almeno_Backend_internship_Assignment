#!/usr/bin/env python
"""
Test script for the Credit Approval System with real data
This script tests the system using the ingested Excel data
"""

import os
import sys
import django
from decimal import Decimal

# Add the project directory to Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Set up Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'credit_system.settings')
django.setup()

from loans.models import Customer, Loan
from loans.services import CreditScoreService


def test_customer_credit_scores():
    """Test credit scoring for several customers"""
    print("=" * 60)
    print("CREDIT SCORING TEST WITH REAL DATA")
    print("=" * 60)
    
    # Get some customers with different loan histories
    customers = Customer.objects.all()[:10]  # First 10 customers
    
    for customer in customers:
        score = CreditScoreService.calculate_credit_score(customer.customer_id)
        loans = customer.loans.all()
        
        print(f"\n👤 Customer: {customer.full_name} (ID: {customer.customer_id})")
        print(f"   Age: {customer.age}, Salary: {customer.monthly_salary}")
        print(f"   Approved Limit: {customer.approved_limit}")
        print(f"   Current Debt: {customer.current_debt}")
        print(f"   Credit Score: {score}/100")
        print(f"   Total Loans: {loans.count()}")
        
        if loans.exists():
            active_loans = loans.filter(status='ACTIVE').count()
            completed_loans = loans.filter(status='COMPLETED').count()
            total_emis_paid = sum(loan.emis_paid_on_time for loan in loans)
            total_emis_expected = sum(loan.tenure for loan in loans)
            
            print(f"   Active Loans: {active_loans}")
            print(f"   Completed Loans: {completed_loans}")
            print(f"   EMIs Paid: {total_emis_paid}/{total_emis_expected}")
            
            if total_emis_expected > 0:
                payment_ratio = total_emis_paid / total_emis_expected
                print(f"   Payment Ratio: {payment_ratio:.2%}")


def test_loan_eligibility():
    """Test loan eligibility for different scenarios"""
    print("\n" + "=" * 60)
    print("LOAN ELIGIBILITY TEST")
    print("=" * 60)
    
    # Test with a customer who has good credit
    good_customer = Customer.objects.filter(current_debt__lt=1000000).first()
    if good_customer:
        print(f"\nTesting with good credit customer: {good_customer.full_name}")
        
        # Test different loan scenarios
        test_cases = [
            (100000, 10.0, 12),   # Low interest, short tenure
            (500000, 15.0, 24),   # Medium loan, higher interest
            (1000000, 18.0, 36),  # Large loan, high interest
        ]
        
        for loan_amount, interest_rate, tenure in test_cases:
            result = CreditScoreService.check_loan_eligibility(
                good_customer.customer_id, loan_amount, interest_rate, tenure
            )
            
            print(f"\n   Loan Request: {loan_amount:,} @ {interest_rate}% for {tenure} months")
            print(f"   Approval: {'APPROVED' if result['approval'] else 'REJECTED'}")
            if 'monthly_installment' in result:
                print(f"   Monthly Payment: {result['monthly_installment']:,.2f}")
            if 'interest_rate' in result and 'corrected_interest_rate' in result:
                if result['interest_rate'] != result['corrected_interest_rate']:
                    print(f"   Corrected Rate: {result['corrected_interest_rate']}%")
            if not result['approval'] and 'message' in result:
                print(f"   Reason: {result['message']}")
    
    # Test with a customer who has high debt
    high_debt_customer = Customer.objects.filter(current_debt__gt=2000000).first()
    if high_debt_customer:
        print(f"\n⚠️  Testing with high debt customer: {high_debt_customer.full_name}")
        print(f"   Current Debt: {high_debt_customer.current_debt:,}")
        print(f"   Approved Limit: {high_debt_customer.approved_limit:,}")
        
        result = CreditScoreService.check_loan_eligibility(
            high_debt_customer.customer_id, 100000, 12.0, 12
        )
        
        print(f"   Loan Request: 100,000 @ 12% for 12 months")
        print(f"   Approval: {'APPROVED' if result['approval'] else 'REJECTED'}")
        if not result['approval'] and 'message' in result:
            print(f"   Reason: {result['message']}")
        elif not result['approval']:
            print(f"   Reason: Credit score too low")


def test_system_statistics():
    """Show system statistics"""
    print("\n" + "=" * 60)
    print("SYSTEM STATISTICS")
    print("=" * 60)
    
    total_customers = Customer.objects.count()
    total_loans = Loan.objects.count()
    active_loans = Loan.objects.filter(status='ACTIVE').count()
    completed_loans = Loan.objects.filter(status='COMPLETED').count()
    
    print(f"📊 Total Customers: {total_customers}")
    print(f"📊 Total Loans: {total_loans}")
    print(f"📊 Active Loans: {active_loans}")
    print(f"📊 Completed Loans: {completed_loans}")
    
    # Credit score distribution
    print(f"\n🎯 Credit Score Distribution:")
    score_ranges = [
        (0, 10, "Very Poor"),
        (11, 30, "Poor"),
        (31, 50, "Fair"),
        (51, 70, "Good"),
        (71, 100, "Excellent")
    ]
    
    for min_score, max_score, label in score_ranges:
        count = 0
        for customer in Customer.objects.all():
            score = CreditScoreService.calculate_credit_score(customer.customer_id)
            if min_score <= score <= max_score:
                count += 1
        print(f"   {label} ({min_score}-{max_score}): {count} customers")
    
    # Loan amount statistics
    if total_loans > 0:
        avg_loan_amount = sum(loan.loan_amount for loan in Loan.objects.all()) / total_loans
        max_loan_amount = max(loan.loan_amount for loan in Loan.objects.all())
        min_loan_amount = min(loan.loan_amount for loan in Loan.objects.all())
        
        print(f"\n💰 Loan Amount Statistics:")
        print(f"   Average Loan: {avg_loan_amount:,.2f}")
        print(f"   Maximum Loan: {max_loan_amount:,.2f}")
        print(f"   Minimum Loan: {min_loan_amount:,.2f}")


def main():
    """Main test function"""
    print("🧪 CREDIT APPROVAL SYSTEM - REAL DATA TEST")
    
    # Test credit scoring
    test_customer_credit_scores()
    
    # Test loan eligibility
    test_loan_eligibility()
    
    # Show statistics
    test_system_statistics()
    
    print("\n" + "=" * 60)
    print("ALL TESTS COMPLETED SUCCESSFULLY!")
    print("=" * 60)


if __name__ == "__main__":
    main() 