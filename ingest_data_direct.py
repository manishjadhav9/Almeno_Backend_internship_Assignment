#!/usr/bin/env python
"""
Direct data ingestion script for the Credit Approval System
This script ingests data from Excel files without requiring Celery
"""

import os
import sys
import django
import pandas as pd
from datetime import datetime
from decimal import Decimal
from django.db import transaction

# Add the project directory to Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Set up Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'credit_system.settings')
django.setup()

from loans.models import Customer, Loan


def ingest_customer_data():
    """Ingest customer data from Excel file"""
    try:
        print("Reading customer data from Excel...")
        df = pd.read_excel('customer_data.xlsx')
        print(f"Found {len(df)} customer records")
        
        with transaction.atomic():
            for _, row in df.iterrows():
                # Check if customer already exists
                customer, created = Customer.objects.get_or_create(
                    customer_id=row['Customer ID'],
                    defaults={
                        'first_name': row['First Name'],
                        'last_name': row['Last Name'],
                        'phone_number': str(row['Phone Number']),
                        'monthly_salary': Decimal(str(row['Monthly Salary'])),
                        'approved_limit': Decimal(str(row['Approved Limit'])),
                        'current_debt': Decimal('0'),  # Will be calculated from loans
                        'age': int(row['Age']),
                    }
                )
                
                if not created:
                    # Update existing customer
                    customer.first_name = row['First Name']
                    customer.last_name = row['Last Name']
                    customer.phone_number = str(row['Phone Number'])
                    customer.monthly_salary = Decimal(str(row['Monthly Salary']))
                    customer.approved_limit = Decimal(str(row['Approved Limit']))
                    customer.age = int(row['Age'])
                    customer.save()
        
        print(f"✓ Successfully ingested {len(df)} customer records")
        return len(df)
    
    except Exception as e:
        print(f"✗ Error ingesting customer data: {str(e)}")
        return 0


def ingest_loan_data():
    """Ingest loan data from Excel file"""
    try:
        print("Reading loan data from Excel...")
        df = pd.read_excel('loan_data.xlsx')
        print(f"Found {len(df)} loan records")
        
        with transaction.atomic():
            for _, row in df.iterrows():
                try:
                    customer = Customer.objects.get(customer_id=row['Customer ID'])
                    
                    # Parse dates
                    start_date = pd.to_datetime(row['Date of Approval']).date()
                    end_date = pd.to_datetime(row['End Date']).date()
                    
                    # Check if loan already exists
                    loan, created = Loan.objects.get_or_create(
                        loan_id=row['Loan ID'],
                        defaults={
                            'customer': customer,
                            'loan_amount': Decimal(str(row['Loan Amount'])),
                            'tenure': int(row['Tenure']),
                            'interest_rate': Decimal(str(row['Interest Rate'])),
                            'monthly_repayment': Decimal(str(row['Monthly payment'])),
                            'emis_paid_on_time': int(row['EMIs paid on Time']),
                            'start_date': start_date,
                            'end_date': end_date,
                            'status': 'ACTIVE' if end_date > datetime.now().date() else 'COMPLETED',
                        }
                    )
                    
                    if not created:
                        # Update existing loan
                        loan.customer = customer
                        loan.loan_amount = Decimal(str(row['Loan Amount']))
                        loan.tenure = int(row['Tenure'])
                        loan.interest_rate = Decimal(str(row['Interest Rate']))
                        loan.monthly_repayment = Decimal(str(row['Monthly payment']))
                        loan.emis_paid_on_time = int(row['EMIs paid on Time'])
                        loan.start_date = start_date
                        loan.end_date = end_date
                        loan.status = 'ACTIVE' if end_date > datetime.now().date() else 'COMPLETED'
                        loan.save()
                
                except Customer.DoesNotExist:
                    print(f"⚠️  Customer {row['Customer ID']} not found for loan {row['Loan ID']}")
                    continue
        
        print(f"✓ Successfully ingested {len(df)} loan records")
        return len(df)
    
    except Exception as e:
        print(f"✗ Error ingesting loan data: {str(e)}")
        return 0


def update_customer_debt():
    """Update customer current debt based on active loans"""
    try:
        print("Updating customer debt...")
        customers = Customer.objects.all()
        updated_count = 0
        
        for customer in customers:
            active_loans = Loan.objects.filter(customer=customer, status='ACTIVE')
            total_debt = sum(loan.loan_amount for loan in active_loans)
            customer.current_debt = total_debt
            customer.save()
            updated_count += 1
        
        print(f"✓ Successfully updated debt for {updated_count} customers")
        return updated_count
    
    except Exception as e:
        print(f"✗ Error updating customer debt: {str(e)}")
        return 0


def main():
    """Main data ingestion function"""
    print("=" * 60)
    print("CREDIT APPROVAL SYSTEM - DATA INGESTION")
    print("=" * 60)
    
    # Ingest customer data
    print("\n1. Ingesting customer data...")
    customer_count = ingest_customer_data()
    
    # Ingest loan data
    print("\n2. Ingesting loan data...")
    loan_count = ingest_loan_data()
    
    # Update customer debt
    print("\n3. Updating customer debt...")
    debt_update_count = update_customer_debt()
    
    # Summary
    print("\n" + "=" * 60)
    print("INGESTION SUMMARY")
    print("=" * 60)
    print(f"✓ Customers ingested: {customer_count}")
    print(f"✓ Loans ingested: {loan_count}")
    print(f"✓ Debt updates: {debt_update_count}")
    
    # Show some statistics
    if customer_count > 0:
        print(f"\n📊 DATABASE STATISTICS:")
        print(f"   Total customers: {Customer.objects.count()}")
        print(f"   Total loans: {Loan.objects.count()}")
        print(f"   Active loans: {Loan.objects.filter(status='ACTIVE').count()}")
        print(f"   Completed loans: {Loan.objects.filter(status='COMPLETED').count()}")
        
        # Show sample data
        print(f"\n📋 SAMPLE DATA:")
        sample_customer = Customer.objects.first()
        if sample_customer:
            print(f"   Sample customer: {sample_customer.full_name} (ID: {sample_customer.customer_id})")
            print(f"   Monthly salary: {sample_customer.monthly_salary}")
            print(f"   Approved limit: {sample_customer.approved_limit}")
            print(f"   Current debt: {sample_customer.current_debt}")
        
        sample_loan = Loan.objects.first()
        if sample_loan:
            print(f"   Sample loan: ID {sample_loan.loan_id}, Amount: {sample_loan.loan_amount}")
            print(f"   Interest rate: {sample_loan.interest_rate}%, Tenure: {sample_loan.tenure} months")
            print(f"   Monthly payment: {sample_loan.monthly_repayment}")
    
    print("\n" + "=" * 60)
    print("DATA INGESTION COMPLETED SUCCESSFULLY!")
    print("=" * 60)


if __name__ == "__main__":
    main() 