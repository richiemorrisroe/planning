import pickle
import logging
import pandas as pd
from django.core.management.base import BaseCommand
from django.db import transaction, models

from geoapp.models import PlanningApplication



logger = logging.getLogger(__name__)

class Command(BaseCommand):
    help = 'Import planning application data from a Parquet file'

    def add_arguments(self, parser):
        parser.add_argument('parquet_file', type=str, help='Path to the Parquet file')

    def handle(self, *args, **options):
        parquet_file_path = options['parquet_file']
        self.stdout.write(f"Starting import from {parquet_file_path}...")

        try:
            df = pd.read_parquet(parquet_file_path)
            self.stdout.write(f"Read {len(df)} records from {parquet_file_path}.")

            # Convert date columns if they are not already datetime objects
            date_columns = [
                'received_date', 'withdrawn_date', 'decision_date', 'decisiondue_date',
                'grant_date', 'expiry_date', 'appeal_decision_date', 'appeal_submitted_date',
                'fi_request_date', 'fi_rec_date'
            ]
            for col in date_columns:
                if col in df.columns:
                    # Convert to date, coercing errors to NaT (Not a Time), which becomes None for DateField
                    # Ensure the column is treated as object type first if it contains mixed types or strings
                    if pd.api.types.is_string_dtype(df[col]) or pd.api.types.is_object_dtype(df[col]):
                         df[col] = pd.to_datetime(df[col], errors='coerce').dt.date
                    elif pd.api.types.is_datetime64_any_dtype(df[col]):
                         df[col] = df[col].dt.date # Extract date part if already datetime


            # Replace pandas' missing value representations (NaN, NaT) with None for Django model compatibility
            df = df.where(pd.notnull(df), None)


            applications_to_create = []
            model_fields = {f.name for f in PlanningApplication._meta.get_fields()}

            for record in df.to_dict('records'):
                # Filter out keys that are not in the PlanningApplication model fields
                # Also handle potential type mismatches explicitly if needed, e.g., ensuring integers for IntegerField
                filtered_record = {}
                for k, v in record.items():
                    if k in model_fields:
                        # Basic type check/conversion example (can be expanded)
                        field_type = PlanningApplication._meta.get_field(k)
                        if isinstance(field_type, models.IntegerField) and v is not None:
                            try:
                                filtered_record[k] = int(v)
                            except (ValueError, TypeError):
                                logger.warning(f"Could not convert value '{v}' to int for field '{k}'. Setting to None.")
                                filtered_record[k] = None # Or handle as error
                        elif isinstance(field_type, models.FloatField) and v is not None:
                             try:
                                filtered_record[k] = float(v)
                             except (ValueError, TypeError):
                                logger.warning(f"Could not convert value '{v}' to float for field '{k}'. Setting to None.")
                                filtered_record[k] = None # Or handle as error
                        else:
                            filtered_record[k] = v

                applications_to_create.append(PlanningApplication(**filtered_record))

            with open('test.pkl', 'wb') as f:
                pickle.dump(applications_to_create, f)

            self.stdout.write(f"Attempting to bulk create {len(applications_to_create)} records...")

            # Use bulk_create for efficiency within a transaction
            with transaction.atomic():
                PlanningApplication.objects.bulk_create(applications_to_create, batch_size=500) # Adjust batch_size as needed

            self.stdout.write(self.style.SUCCESS(f'{len(applications_to_create)} {PlanningApplication.__name__} records imported successfully.'))

        except FileNotFoundError:
            logger.error(f"Error: The file {parquet_file_path} was not found.")
            self.stderr.write(self.style.ERROR(f"Error: The file {parquet_file_path} was not found."))
        except Exception as e:
            logger.exception(f"An error occurred during import: {e}") # Use logger.exception to include traceback
            self.stderr.write(self.style.ERROR(f"An error occurred during import: {e}"))
