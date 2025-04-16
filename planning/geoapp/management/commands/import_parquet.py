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
        csv_file = options['csv_file']
        with open(csv_file, 'r') as file:
            reader = csv.DictReader(file)
            
            for row in reader:
                print(row)
                ed_id_str = row['ed_id'].rjust(5)
                electoral_district_name = row['electoral_district_name']
                nuts4 = row['NUTS4']
                nuts3 = row['NUTS3']
                nuts2 = row['NUTS2']
                nuts1 = row['NUTS1']
                absolute_deprivation = float(row['absolute_deprivation'])
                relative_deprivation = float(row['relative_deprivation'])
                total_population = int(row['total_population'])
                population_change = float(row['population_change'])
                age_dependency = float(row['age_dependency'])
                lone_parents_prop = float(row['lone_parents_prop'])
                low_education_prop = float(row['low_education_prop'])
                high_education_prop = float(row['high_education_prop'])
                higher_professional_prop = float(row['higher_professional_prop'])
                low_skill_prop = float(row['low_skill_prop'])
                male_unemployment_prop = float(row['male_unemployment_prop'])
                female_unemployment_prop = float(row['female_unemployment_prop'])
                people_per_room = float(row['people_per_room'])
                local_authority_rent_prop = float(row['local_authority_rent_prop'])
                private_rent_prop = float(row['private_rent_prop'])
                own_house_prop = float(row['own_house_prop'])
                census_year = int(row['census_year'])

                # Assuming the ElectoralDistrict model has an 'ed_id' field
                logger.warning(f"{ed_id_str=}")
                electoral_district = ElectoralDistrict.objects.get(ed_id_str=ed_id_str)

                deprivation_index = DeprivationIndex(
                    electoral_district=electoral_district,
                    ed_id_str=ed_id_str,
                    electoral_district_name=electoral_district_name,
                    nuts4=nuts4,
                    nuts3=nuts3,
                    nuts2=nuts2,
                    nuts1=nuts1,
                    absolute_deprivation=absolute_deprivation,
                    relative_deprivation=relative_deprivation,
                    total_population=total_population,
                    population_change=population_change,
                    age_dependency=age_dependency,
                    lone_parents_prop=lone_parents_prop,
                    low_education_prop=low_education_prop,
                    high_education_prop=high_education_prop,
                    higher_professional_prop=higher_professional_prop,
                    low_skill_prop=low_skill_prop,
                    male_unemployment_prop=male_unemployment_prop,
                    female_unemployment_prop=female_unemployment_prop,
                    people_per_room=people_per_room,
                    local_authority_rent_prop=local_authority_rent_prop,
                    private_rent_prop=private_rent_prop,
                    own_house_prop=own_house_prop,
                    census_year=census_year
                )
                deprivation_index.save()

        self.stdout.write(self.style.SUCCESS('Deprivation index data imported successfully.'))
