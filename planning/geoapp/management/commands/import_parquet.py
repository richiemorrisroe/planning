import pickle
import logging
import pandas as pd
from django.core.management.base import BaseCommand
from django.db import transaction, models
from django.contrib.gis.geos import Point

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

            applications_to_create = []
            # Store field objects keyed by name for efficient lookup
            model_fields = {f.name: f for f in PlanningApplication._meta.get_fields()}
            # Identify date field names
            date_field_names = {f.name for f in model_fields.values() if isinstance(f, models.DateField)}

            self.stdout.write("Processing records and preparing for database insertion...")
            # Pre-extract lat/lon columns if they exist for efficiency
            lat_col = record.get('latitude')
            lon_col = record.get('longitude')

            for record in df.to_dict('records'):
                filtered_record = {}
                latitude = record.get('latitude')
                longitude = record.get('longitude')
                point = None

                # Create Point object if lat/lon are valid
                if latitude is not None and longitude is not None and pd.notna(latitude) and pd.notna(longitude):
                    try:
                        point = Point(float(longitude), float(latitude), srid=4326)
                    except (ValueError, TypeError):
                        logger.warning(f"Could not create Point from lon='{longitude}', lat='{latitude}' for record. Setting location to None.")

                for k, v in record.items():
                    # Skip original lat/lon fields as they are replaced by 'location'
                    if k in ['latitude', 'longitude']:
                        continue

                    if k in model_fields:
                        field_type = model_fields[k]

                        # 1. Handle nulls universally first (covers None, NaN, NaT)
                        if pd.isna(v):
                            filtered_record[k] = None
                            continue # Move to next key-value pair

                        # 2. Handle specific field types
                        if k in date_field_names:
                            try:
                                # Convert to datetime, coerce errors, then get date object
                                date_obj = pd.to_datetime(v, errors='coerce').date()
                                # Double-check if conversion resulted in NaT (though pd.isna should handle)
                                if pd.isna(date_obj):
                                     filtered_record[k] = None
                                else:
                                     # Ensure it's a standard Python date object
                                     filtered_record[k] = date_obj.to_pydatetime().date() if hasattr(date_obj, 'to_pydatetime') else date_obj

                            except Exception as e:
                                logger.warning(f"Could not convert value '{v}' (type: {type(v)}) to date for field '{k}': {e}. Setting to None.")
                                filtered_record[k] = None
                        elif isinstance(field_type, models.IntegerField):
                            try:
                                # Remove potential decimals before converting to int
                                filtered_record[k] = int(float(v))
                            except (ValueError, TypeError):
                                logger.warning(f"Could not convert value '{v}' to int for field '{k}'. Setting to None.")
                                filtered_record[k] = None
                        elif isinstance(field_type, models.FloatField):
                             try:
                                filtered_record[k] = float(v)
                             except (ValueError, TypeError):
                                logger.warning(f"Could not convert value '{v}' to float for field '{k}'. Setting to None.")
                                filtered_record[k] = None
                        elif isinstance(field_type, (models.CharField, models.TextField)):
                             # Ensure value is a string for text-based fields
                             filtered_record[k] = str(v)
                        else:
                            # For other field types (e.g., BooleanField if added later), pass as is
                            filtered_record[k] = v
                    # else: key from parquet not in model, ignore

                # Add the location Point object
                if 'location' in model_fields:
                    filtered_record['location'] = point

                applications_to_create.append(PlanningApplication(**filtered_record))

            self.stdout.write(f"Processed {len(applications_to_create)} records. Attempting bulk create...")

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
