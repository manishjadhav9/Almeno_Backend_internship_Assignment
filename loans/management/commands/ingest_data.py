from django.core.management.base import BaseCommand
from loans.tasks import ingest_customer_data, ingest_loan_data, update_customer_debt


class Command(BaseCommand):
    help = 'Ingest customer and loan data from Excel files'

    def handle(self, *args, **options):
        self.stdout.write('Starting data ingestion...')
        
        # Ingest customer data
        self.stdout.write('Ingesting customer data...')
        customer_result = ingest_customer_data.delay()
        self.stdout.write(f'Customer data ingestion: {customer_result.get()}')
        
        # Ingest loan data
        self.stdout.write('Ingesting loan data...')
        loan_result = ingest_loan_data.delay()
        self.stdout.write(f'Loan data ingestion: {loan_result.get()}')
        
        # Update customer debt
        self.stdout.write('Updating customer debt...')
        debt_result = update_customer_debt.delay()
        self.stdout.write(f'Debt update: {debt_result.get()}')
        
        self.stdout.write(self.style.SUCCESS('Data ingestion completed successfully!')) 