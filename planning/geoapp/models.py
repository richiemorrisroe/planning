import datetime as dt

from django.db import models


class PlanningApplication(models.Model):
    latitude = models.FloatField(db_column="Latitude")
    longitude = models.FloatField(db_column="Longitude")
    application_number = models.CharField(max_length=100, db_column="ApplicationNumber")
    application_status = models.CharField(max_length=100, db_column="ApplicationStatus")
    decision = models.CharField(max_length=100, null=True, blank=True, db_column="Decision")
    development_address = models.TextField(db_column="DevelopmentAddress")
    development_postcode = models.TextField(null=True)
    itm_easting = models.IntegerField(null=True)
    itm_northing = models.IntegerField(null=True)
    application_type = models.CharField(max_length=10000, null=True)
    applicant_forename = models.CharField(max_length=200, null=True)
    applicant_surname = models.CharField(max_length=200, null=True)
    land_use_code = models.CharField(max_length=100, null=True)
    area_of_site = models.FloatField(null=True)
    num_residential_units = models.IntegerField(default=0)
    one_off_house = models.CharField(max_length=100, null=True)
    floor_area = models.FloatField(null=True)
    received_date = models.DateField(default=dt.date(year=1970, month=1, day=1))
    withdrawn_date = models.DateField(default=dt.date(year=1970, month=1, day=1))
    decision_date = models.DateField(default=dt.date(year=1970, month=1, day=1))
    decisiondue_date = models.DateField(default=dt.date(year=1970, month=1, day=1))
    grant_date = models.DateField(default=dt.date(year=1970, month=1, day=1))
    expiry_date = models.DateField(default=dt.date(year=1970, month=1, day=1))
    appeal_decision_date = models.DateField(default=dt.date(year=1970, month=1, day=1))
    appeal_submitted_date = models.DateField(default=dt.date(year=1970, month=1, day=1))
    fi_request_date = models.DateField(default=dt.date(year=1970, month=1, day=1))
    fi_rec_date = models.DateField(default=dt.date(year=1970, month=1, day=1))
    linkappdetails = models.CharField(max_length=400, null=True)
    one_off_kpi = models.CharField(max_length=10, null=True)

    class Meta:
        db_table = "planning_applications_latlong"

# Create your models here.
