import logging
from django.core.management.base import BaseCommand
import pandas

from geoapp.models import PlanningApplication



logger = logging.getLogger(__name__)

class Command(BaseCommand):
    help = 'Import deprivation index data from CSV'

    def add_arguments(self, parser):
        parser.add_argument('csv_file', type=str, help='Path to the CSV file')

    def handle(self, *args, **options):
        

        self.stdout.write(self.style.SUCCESS(f'{PlanningApplication.__name__} data imported successfully.'))
