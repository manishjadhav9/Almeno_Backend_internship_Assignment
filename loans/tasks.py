import pandas as pd
from datetime import datetime
from decimal import Decimal
from celery import shared_task
from django.db import transaction
from .models import Customer, Loan


@shared_task
def ingest_customer_data():
    """Ingest customer data from Excel file"""
    try:
        # Read customer data from Excel
        df = pd.read_excel('customer_data.xlsx')
        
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
        
        return f"Successfully ingested {len(df)} customer records"
    
    except Exception as e:
        return f"Error ingesting customer data: {str(e)}"


@shared_task
def ingest_loan_data():
    """Ingest loan data from Excel file"""
    try:
        # Read loan data from Excel
        df = pd.read_excel('loan_data.xlsx')
        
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
                    print(f"Customer {row['Customer ID']} not found for loan {row['Loan ID']}")
                    continue
        
        return f"Successfully ingested {len(df)} loan records"
    
    except Exception as e:
        return f"Error ingesting loan data: {str(e)}"


@shared_task
def update_customer_debt():
    """Update customer current debt based on active loans"""
    try:
        customers = Customer.objects.all()
        
        for customer in customers:
            active_loans = Loan.objects.filter(customer=customer, status='ACTIVE')
            total_debt = sum(loan.loan_amount for loan in active_loans)
            customer.current_debt = total_debt
            customer.save()
        
        return f"Successfully updated debt for {customers.count()} customers"
    
    except Exception as e:
        return f"Error updating customer debt: {str(e)}" 