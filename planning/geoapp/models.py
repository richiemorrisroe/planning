import datetime as dt

from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from django.contrib.gis.db import models as gis_models
from django.db import models
from django.utils import timezone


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



class UserManager(BaseUserManager):
    def create_user(self, email, password=None, **extra_fields):
        if not email:
            raise ValueError('The Email field must be set')
        email = self.normalize_email(email)
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)

        if extra_fields.get('is_staff') is not True:
            raise ValueError('Superuser must have is_staff=True.')
        if extra_fields.get('is_superuser') is not True:
            raise ValueError('Superuser must have is_superuser=True.')

        return self.create_user(email, password, **extra_fields)


class User(AbstractBaseUser, PermissionsMixin):
    email = models.EmailField(unique=True)
    is_staff = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    date_joined = models.DateTimeField(default=timezone.now)
    saved_applications = models.ManyToManyField('PlanningApplication', blank=True, related_name='saved_by_users')

    objects = UserManager()

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = []

    def __str__(self):
        return self.email



# Create your models here.
