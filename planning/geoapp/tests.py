
from django.test import TestCase
import pytest

from geoapp.models import PlanningApplication
from geoapp.views import home, get_points

# Create your tests here.
def test_1_is_equal_to_1():
    assert 1 == 1

@pytest.mark.django_db    
def test_planning_application_can_be_loaded():
    app = PlanningApplication.objects.get(application_number=1)
    assert app is not None
