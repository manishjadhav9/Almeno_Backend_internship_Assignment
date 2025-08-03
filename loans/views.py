from rest_framework import status
from rest_framework.decorators import api_view
from rest_framework.response import Response
from django.shortcuts import get_object_or_404
from datetime import datetime, date
from decimal import Decimal

from .models import Customer, Loan
from .serializers import (
    CustomerRegistrationSerializer, CustomerSerializer, LoanSerializer,
    LoanEligibilitySerializer, LoanCreateSerializer, CustomerLoanSerializer
)
from .services import CreditScoreService


@api_view(['POST'])
def register_customer(request):
    """Register a new customer"""
    serializer = CustomerRegistrationSerializer(data=request.data)
    
    if serializer.is_valid():
        try:
            customer = serializer.save()
            response_data = {
                'customer_id': customer.customer_id,
                'name': customer.full_name,
                'age': customer.age,
                'monthly_income': customer.monthly_salary,
                'approved_limit': customer.approved_limit,
                'phone_number': customer.phone_number
            }
            return Response(response_data, status=status.HTTP_201_CREATED)
        except Exception as e:
            return Response(
                {'error': f'Failed to create customer: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
    
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(['POST'])
def check_loan_eligibility(request):
    """Check loan eligibility for a customer"""
    serializer = LoanEligibilitySerializer(data=request.data)
    
    if serializer.is_valid():
        try:
            customer_id = serializer.validated_data['customer_id']
            loan_amount = serializer.validated_data['loan_amount']
            interest_rate = serializer.validated_data['interest_rate']
            tenure = serializer.validated_data['tenure']
            
            eligibility_result = CreditScoreService.check_loan_eligibility(
                customer_id, loan_amount, interest_rate, tenure
            )
            
            response_data = {
                'customer_id': eligibility_result['customer_id'],
                'approval': eligibility_result['approval'],
                'interest_rate': eligibility_result['interest_rate'],
                'corrected_interest_rate': eligibility_result['corrected_interest_rate'],
                'tenure': eligibility_result['tenure'],
                'monthly_installment': eligibility_result['monthly_installment']
            }
            
            return Response(response_data, status=status.HTTP_200_OK)
            
        except Exception as e:
            return Response(
                {'error': f'Failed to check eligibility: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
    
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(['POST'])
def create_loan(request):
    """Create a new loan for a customer"""
    serializer = LoanCreateSerializer(data=request.data)
    
    if serializer.is_valid():
        try:
            customer_id = serializer.validated_data['customer_id']
            loan_amount = serializer.validated_data['loan_amount']
            interest_rate = serializer.validated_data['interest_rate']
            tenure = serializer.validated_data['tenure']
            
            # Check eligibility first
            eligibility_result = CreditScoreService.check_loan_eligibility(
                customer_id, loan_amount, interest_rate, tenure
            )
            
            if not eligibility_result['approval']:
                return Response({
                    'loan_id': None,
                    'customer_id': customer_id,
                    'loan_approved': False,
                    'message': eligibility_result.get('message', 'Loan not approved based on eligibility criteria'),
                    'monthly_installment': eligibility_result['monthly_installment']
                }, status=status.HTTP_400_BAD_REQUEST)
            
            # Create the loan
            customer = Customer.objects.get(customer_id=customer_id)
            
            # Calculate end date
            start_date = date.today()
            end_date = date(start_date.year + tenure // 12, start_date.month, start_date.day)
            if tenure % 12 != 0:
                end_date = date(end_date.year, end_date.month + tenure % 12, end_date.day)
            
            loan = Loan.objects.create(
                customer=customer,
                loan_amount=loan_amount,
                tenure=tenure,
                interest_rate=eligibility_result['corrected_interest_rate'],
                monthly_repayment=eligibility_result['monthly_installment'],
                emis_paid_on_time=0,
                start_date=start_date,
                end_date=end_date,
                status='ACTIVE'
            )
            
            # Update customer current debt
            customer.current_debt += loan_amount
            customer.save()
            
            return Response({
                'loan_id': loan.loan_id,
                'customer_id': customer_id,
                'loan_approved': True,
                'message': 'Loan approved successfully',
                'monthly_installment': eligibility_result['monthly_installment']
            }, status=status.HTTP_201_CREATED)
            
        except Customer.DoesNotExist:
            return Response(
                {'error': 'Customer not found'},
                status=status.HTTP_404_NOT_FOUND
            )
        except Exception as e:
            return Response(
                {'error': f'Failed to create loan: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
    
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(['GET'])
def view_loan(request, loan_id):
    """View loan details and customer details"""
    try:
        loan = get_object_or_404(Loan, loan_id=loan_id)
        
        response_data = {
            'loan_id': loan.loan_id,
            'customer': {
                'id': loan.customer.customer_id,
                'first_name': loan.customer.first_name,
                'last_name': loan.customer.last_name,
                'phone_number': loan.customer.phone_number,
                'age': loan.customer.age
            },
            'loan_approved': loan.status == 'ACTIVE',
            'loan_amount': loan.loan_amount,
            'interest_rate': loan.interest_rate,
            'monthly_installment': loan.monthly_repayment,
            'tenure': loan.tenure
        }
        
        return Response(response_data, status=status.HTTP_200_OK)
        
    except Exception as e:
        return Response(
            {'error': f'Failed to retrieve loan: {str(e)}'},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@api_view(['GET'])
def view_customer_loans(request, customer_id):
    """View all current loan details by customer id"""
    try:
        customer = get_object_or_404(Customer, customer_id=customer_id)
        loans = Loan.objects.filter(customer=customer)
        
        serializer = CustomerLoanSerializer(loans, many=True)
        
        return Response(serializer.data, status=status.HTTP_200_OK)
        
    except Exception as e:
        return Response(
            {'error': f'Failed to retrieve customer loans: {str(e)}'},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )
