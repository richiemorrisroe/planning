import datetime as dt

from django.core.management.base import BaseCommand, CommandError

from geoapp.models import PlanningApplication


class Command(BaseCommand):
    help = "Updates a specific planning application to test email notifications."

    def add_arguments(self, parser):
        parser.add_argument(
            "pk", type=int, help="The primary key of the planning application to update."
        )

    def handle(self, *args, **options):
        pk = options["pk"]
        try:
            application = PlanningApplication.objects.get(pk=pk)
        except PlanningApplication.DoesNotExist:
            raise CommandError(f'PlanningApplication with pk "{pk}" does not exist.')

        # Make some changes to trigger the email
        self.stdout.write(f"Updating application {pk}...")
        application.application_status = f"Updated Status {dt.datetime.now()}"
        application.decision = "GRANTED"
        application.decision_date = dt.date.today()

        application.save()

        self.stdout.write(
            self.style.SUCCESS(f"Successfully updated application {pk}.")
        )
