from django.db import models

class PlanningApplication(models.Model):
    latitude = models.FloatField(db_column="Latitude")
    longitude = models.FloatField(db_column="Longitude")
    application_number = models.CharField(max_length=100, db_column="ApplicationNumber")
    application_status = models.CharField(max_length=100, db_column="ApplicationStatus")
    decision = models.CharField(max_length=100, null=True, blank=True, db_column="Decision")
    development_address = models.TextField(db_column="DevelopmentAddress")

    class Meta:
        db_table = 'planning_applications_latlong'

# Create your models here.
