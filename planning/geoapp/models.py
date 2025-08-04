import datetime as dt

from django.conf import settings
from django.contrib.gis.db import models as gis_models
from django.core.mail import send_mail
from django.db import models
from django.template.loader import render_to_string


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
    saved_by = models.ManyToManyField(
        settings.AUTH_USER_MODEL, related_name="saved_applications", blank=True
    )

    def _get_changed_fields(self, old_instance):
        changed_fields = []
        fields_to_check = [
            'application_status', 'decision', 'development_address',
            'development_description', 'decision_date', 'floor_area',
            'num_residential_units', 'linkappdetails',
            'received_date', 'applicant_forename', 'applicant_surname',
        ]
        for field_name in fields_to_check:
            old_value = getattr(old_instance, field_name)
            new_value = getattr(self, field_name)
            if old_value != new_value:
                changed_fields.append({
                    'name': self._meta.get_field(field_name).verbose_name.replace("_", " ").title(),
                    'old': old_value,
                    'new': new_value,
                })
        return changed_fields

    def save(self, *args, **kwargs):
        is_update = self.pk is not None
        if is_update:
            try:
                old_instance = PlanningApplication.objects.get(pk=self.pk)
            except PlanningApplication.DoesNotExist:
                is_update = False

        super().save(*args, **kwargs)

        if is_update:
            changed_fields = self._get_changed_fields(old_instance)
            if changed_fields:
                for user in self.saved_by.all():
                    if user.email:
                        context = {
                            'user': user,
                            'application': self,
                            'changed_fields': changed_fields,
                        }
                        subject = render_to_string('geoapp/email/update_notification_subject.txt', context).strip()
                        body = render_to_string('geoapp/email/update_notification.txt', context)
                        send_mail(subject, body, None, [user.email])


class UserProfile(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='profile')
    home_location = gis_models.PointField(srid=4326, null=True, blank=True)


# Create your models here.
