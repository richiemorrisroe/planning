import datetime as dt

from django.contrib.auth.models import AbstractUser
from django.contrib.gis.db import models as gis_models
from django.db import models


class PlanningApplication(models.Model):
    location = gis_models.PointField(srid=4326, null=True, blank=True)  # WGS84
    application_number = models.CharField(max_length=100)
    application_status = models.CharField(max_length=100, null=True, blank=True)
    decision = models.CharField(max_length=100, null=True, blank=True)
    development_address = models.TextField(null=True)
    development_postcode = models.TextField(null=True)
    development_description = models.TextField(null=True)
    itm_easting = models.IntegerField(null=True)
    itm_northing = models.IntegerField(null=True)
    application_type = models.CharField(max_length=10000, null=True)
    applicant_forename = models.CharField(max_length=200, null=True)
    applicant_surname = models.CharField(max_length=200, null=True)
    land_use_code = models.CharField(max_length=100, null=True)
    area_of_site = models.FloatField(null=True)
    num_residential_units = models.IntegerField(default=0, null=True)
    one_off_house = models.CharField(max_length=100, null=True)
    floor_area = models.FloatField(null=True)
    received_date = models.DateField(null=True,default=dt.date(year=1970, month=1, day=1))
    withdrawn_date = models.DateField(null=True, default=dt.date(year=1970, month=1, day=1))
    decision_date = models.DateField(null=True, default=dt.date(year=1970, month=1, day=1))
    decisiondue_date = models.DateField(null=True, default=dt.date(year=1970, month=1, day=1))
    grant_date = models.DateField(null=True, default=dt.date(year=1970, month=1, day=1))
    expiry_date = models.DateField(null=True, default=dt.date(year=1970, month=1, day=1))
    appeal_decision_date = models.DateField(null=True, default=dt.date(year=1970, month=1, day=1))
    appeal_submitted_date = models.DateField(null=True, default=dt.date(year=1970, month=1, day=1))
    fi_request_date = models.DateField(null=True, default=dt.date(year=1970, month=1, day=1))
    fi_rec_date = models.DateField(null=True, default=dt.date(year=1970, month=1, day=1))
    linkappdetails = models.CharField(null=True, max_length=400)
    one_off_kpi = models.CharField(null=True, max_length=10)



# Create your models here.


class Person(AbstractUser):
    email = models.EmailField(unique=True)
    saved_applications = models.ManyToManyField(
        'PlanningApplication',
        blank=True,
        related_name="saved_by"
    )

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['username'] # username is still required for createsuperuser
