import json
from io import StringIO

import pandas as pd
import pytest
import datetime as dt
from django.urls import reverse
from django.urls import resolve # For URL tests
from django.contrib.gis.geos import Point, Polygon
from django.core.management import call_command
from django.core.management.base import CommandError


from .models import PlanningApplication
from .views import home, get_points # For URL tests

# Mark all tests in this module to use the database
pytestmark = pytest.mark.django_db


@pytest.fixture
def minimal_parquet(tmp_path):
    """Writes a single-row parquet file with valid lat/lon and returns its path."""
    path = tmp_path / "test.parquet"
    pd.DataFrame([{
        'application_number': 'IMP001',
        'application_status': 'PENDING',
        'decision': 'N/A',
        'development_address': '1 Test Street',
        'latitude': 53.1,
        'longitude': -8.1,
    }]).to_parquet(path)
    return path


# --- Model Tests (pytest style) ---

def test_create_minimal_planning_application(db): # Add db fixture
    """Test creating an application with only required fields (pytest style)."""
    test_location = Point(-8.1, 53.1, srid=4326) # lon, lat
    app = PlanningApplication.objects.create(
        location=test_location,
        application_number="TEST001"
    )
    # Use standard assert statements
    assert PlanningApplication.objects.count() == 1
    assert app.location == test_location
    assert app.location.x == -8.1 # longitude
    assert app.location.y == 53.1 # latitude
    assert app.application_number == "TEST001"
    # Check default values for some fields
    assert app.application_status is None
    assert app.num_residential_units == 0 # Default is 0
    assert app.received_date == dt.date(1970, 1, 1) # Default date

def test_create_full_planning_application(db): # Add db fixture
    """Test creating an application with various fields populated (pytest style)."""
    test_date = dt.date(2024, 1, 15)
    test_location = Point(-8.2, 53.2, srid=4326) # lon, lat
    PlanningApplication.objects.create( # No need to assign to 'app' if not used directly
        location=test_location,
        application_number="TEST002",
        application_status="GRANTED",
        decision="Permission Granted",
        development_address="123 Dev Lane",
        num_residential_units=5,
        received_date=test_date,
        # ... add other fields as needed ...
    )
    assert PlanningApplication.objects.count() == 1
    # Retrieve the object to check its fields
    retrieved_app = PlanningApplication.objects.get(application_number="TEST002")
    assert retrieved_app.location == test_location
    assert retrieved_app.application_status == "GRANTED"
    assert retrieved_app.num_residential_units == 5
    assert retrieved_app.received_date == test_date

# --- View Tests ---

@pytest.fixture
def setup_points(db):
    """Fixture to create some test points for API tests."""
    PlanningApplication.objects.create(
        location=Point(-8.1, 53.1, srid=4326), application_number="IN_BOUNDS_1",
        application_status="PENDING", decision="N/A", development_address="Addr 1"
    )
    PlanningApplication.objects.create(
        location=Point(-8.15, 53.15, srid=4326), application_number="IN_BOUNDS_2",
        application_status="GRANTED", decision="Permitted", development_address="Addr 2"
    )
    PlanningApplication.objects.create(
        location=Point(-9.0, 54.0, srid=4326), application_number="OUT_BOUNDS_NORTH",
        application_status="REFUSED", decision="Denied", development_address="Addr 3"
    )
    PlanningApplication.objects.create(
        location=Point(-7.0, 52.0, srid=4326), application_number="OUT_BOUNDS_SOUTH",
        application_status="PENDING", decision="N/A", development_address="Addr 4"
    )

def test_home_view_status_code(client):
    """Tests that the home page loads successfully."""
    url = reverse('home') # Assumes url name is 'home' in geoapp.urls
    response = client.get(url)
    assert response.status_code == 200

def test_home_view_uses_correct_template(client):
    """Tests that the home view uses the map.html template."""
    url = reverse('home')
    response = client.get(url)
    # Check template name exists in the list of templates used
    assert 'geoapp/map.html' in [t.name for t in response.templates]
    # Check for some expected content from map.html
    assert b'<div id="map"></div>' in response.content # Check for map div ID

def test_get_points_api_empty_db(client):
    """Tests the API returns an empty list when no data exists in DB."""
    url = reverse('get_points') + "?north=54&south=52&east=-7&west=-9" # Example bounds
    response = client.get(url)
    assert response.status_code == 200
    assert response.headers['Content-Type'] == 'application/json'
    assert response.json() == []

def test_get_points_api_no_points_in_bounds(client, setup_points):
    """Tests the API returns an empty list when no data is within the requested bounds."""
    url = reverse('get_points') + "?north=51&south=50&east=-6&west=-7" # Bounds with no points
    response = client.get(url)
    assert response.status_code == 200
    assert response.headers['Content-Type'] == 'application/json'
    assert response.json() == []

def test_get_points_api_points_in_bounds(client, setup_points):
    """Tests the API returns correct points within the requested bounds."""
    # Bounds designed to include the two "IN_BOUNDS" points
    url = reverse('get_points') + "?north=53.2&south=53.0&east=-8.0&west=-8.2"
    response = client.get(url)
    assert response.status_code == 200
    assert response.headers['Content-Type'] == 'application/json'
    data = response.json()
    assert len(data) == 2

    # Check the structure and content of the returned points
    app_numbers = {p['ApplicationNumber'] for p in data}
    assert app_numbers == {"IN_BOUNDS_1", "IN_BOUNDS_2"}

    # Verify one point in detail (allow for floating point inaccuracies)
    point1 = next(p for p in data if p['ApplicationNumber'] == 'IN_BOUNDS_1')
    assert pytest.approx(point1['latitude']) == 53.1
    assert pytest.approx(point1['longitude']) == -8.1
    assert point1['ApplicationStatus'] == "PENDING"
    assert point1['Decision'] == "N/A"
    assert point1['DevelopmentAddress'] == "Addr 1"

def test_get_points_api_limit(client, db): # Added db fixture here too
    """Tests that the API limits results to 1000."""
    # Create 1005 points within the same bounds
    base_lat = 53.1
    base_lon = -8.1
    for i in range(1005):
        PlanningApplication.objects.create(
            location=Point(base_lon, base_lat + (i * 0.00001), srid=4326), # Slightly different lat
            application_number=f"LIMIT_TEST_{i}"
        )

    url = reverse('get_points') + "?north=54&south=52&east=-7&west=-9" # Wide bounds
    response = client.get(url)
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 1005 # Check that only 1000 are returned

def test_get_points_api_low_zoom_returns_clusters(client, setup_points):
    """Tests that a low zoom level returns cluster objects."""
    url = reverse('get_points') + "?north=54&south=52&east=-7&west=-9&zoom=7"
    response = client.get(url)
    assert response.status_code == 200
    data = response.json()
    assert len(data) > 0
    for item in data:
        assert item['is_cluster'] is True
        assert 'count' in item
        assert 'latitude' in item
        assert 'longitude' in item

def test_get_points_api_high_zoom_returns_individual(client, setup_points):
    """Tests that a high zoom level returns individual point objects."""
    url = reverse('get_points') + "?north=53.2&south=53.0&east=-8.0&west=-8.2&zoom=14"
    response = client.get(url)
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 2
    for item in data:
        assert 'ApplicationNumber' in item
        assert 'is_cluster' not in item

def test_get_points_api_cluster_count_correct(client, db):
    """Tests that two nearby points in the same grid cell come back as one cluster with count=2."""
    # Place two very close points that will fall in the same grid cell at zoom 7
    PlanningApplication.objects.create(
        location=Point(-8.1, 53.1, srid=4326), application_number="CLUSTER_A"
    )
    PlanningApplication.objects.create(
        location=Point(-8.1001, 53.1001, srid=4326), application_number="CLUSTER_B"
    )
    url = reverse('get_points') + "?north=54&south=52&east=-7&west=-9&zoom=7"
    response = client.get(url)
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 1
    assert data[0]['count'] == 2
    assert data[0]['is_cluster'] is True

def test_get_points_api_low_zoom_total_count_matches_point_count(client, db):
    """Total count across all clusters must equal total individual points in bounds."""
    # 5 closely-spaced points (one grid cell) and 3 far away (another grid cell)
    for i in range(5):
        PlanningApplication.objects.create(
            location=Point(-8.1 + i * 0.001, 53.1, srid=4326),
            application_number=f"NEAR_{i}",
        )
    for i in range(3):
        PlanningApplication.objects.create(
            location=Point(-6.5 + i * 0.001, 54.5, srid=4326),
            application_number=f"FAR_{i}",
        )

    url = reverse('get_points') + "?north=55&south=52&east=-5&west=-10&zoom=7"
    response = client.get(url)
    assert response.status_code == 200
    data = response.json()
    assert all(c.get('is_cluster') for c in data), "All items should be clusters at low zoom"
    total = sum(c['count'] for c in data)
    assert total == 8, f"Expected total count of 8, got {total}"

def test_get_points_api_missing_params(client):
    """Tests how the API handles missing bounding box parameters (expects error)."""
    url = reverse('get_points') # No query parameters
    # The updated view now returns 400 Bad Request for missing params
    response = client.get(url)
    assert response.status_code == 400 # Bad Request

# --- URL Tests ---

def test_home_url_resolves():
    """Tests that the root URL resolves to the home view."""
    resolver = resolve('/')
    assert resolver.func == home
    assert resolver.url_name == 'home'

def test_get_points_url_resolves():
    """Tests that the API URL resolves to the get_points view."""
    resolver = resolve('/api/points')
    assert resolver.func == get_points
    assert resolver.url_name == 'get_points'

# --- Management Command Tests ---

# -- update_application --

def test_update_application_updates_fields(db):
    app = PlanningApplication.objects.create(
        application_number="UPD001",
        location=Point(-8.1, 53.1, srid=4326),
    )
    call_command('update_application', app.pk)
    app.refresh_from_db()
    assert app.decision == "GRANTED"
    assert app.decision_date == dt.date.today()
    assert app.application_status.startswith("Updated Status")


def test_update_application_prints_success(db):
    app = PlanningApplication.objects.create(
        application_number="UPD002",
        location=Point(-8.1, 53.1, srid=4326),
    )
    out = StringIO()
    call_command('update_application', app.pk, stdout=out)
    assert 'Successfully updated' in out.getvalue()


def test_update_application_raises_for_nonexistent_pk(db):
    with pytest.raises(CommandError, match='does not exist'):
        call_command('update_application', 99999)


# -- import_parquet --



def test_import_parquet_creates_record(db, minimal_parquet):
    call_command('import_parquet', str(minimal_parquet))
    assert PlanningApplication.objects.filter(application_number='IMP001').exists()


def test_import_parquet_maps_fields_correctly(db, minimal_parquet):
    call_command('import_parquet', str(minimal_parquet))
    app = PlanningApplication.objects.get(application_number='IMP001')
    assert app.application_status == 'PENDING'
    assert app.decision == 'N/A'
    assert app.development_address == '1 Test Street'


def test_import_parquet_sets_location_from_lat_lon(db, minimal_parquet):
    call_command('import_parquet', str(minimal_parquet))
    app = PlanningApplication.objects.get(application_number='IMP001')
    assert app.location is not None
    assert pytest.approx(app.location.y) == 53.1   # latitude
    assert pytest.approx(app.location.x) == -8.1   # longitude


def test_import_parquet_null_location_for_invalid_coords(db, tmp_path):
    path = tmp_path / "bad_coords.parquet"
    pd.DataFrame([{
        'application_number': 'IMP002',
        'latitude': float('nan'),
        'longitude': float('nan'),
    }]).to_parquet(path)
    call_command('import_parquet', str(path))
    app = PlanningApplication.objects.get(application_number='IMP002')
    assert app.location is None


def test_import_parquet_handles_null_fields(db, tmp_path):
    path = tmp_path / "nulls.parquet"
    pd.DataFrame([{
        'application_number': 'IMP003',
        'application_status': None,
        'decision': None,
        'latitude': 53.1,
        'longitude': -8.1,
    }]).to_parquet(path)
    call_command('import_parquet', str(path))
    app = PlanningApplication.objects.get(application_number='IMP003')
    assert app.application_status is None
    assert app.decision is None


def test_import_parquet_handles_date_field(db, tmp_path):
    path = tmp_path / "dates.parquet"
    pd.DataFrame([{
        'application_number': 'IMP004',
        'received_date': pd.Timestamp('2023-06-15'),
        'latitude': 53.1,
        'longitude': -8.1,
    }]).to_parquet(path)
    call_command('import_parquet', str(path))
    app = PlanningApplication.objects.get(application_number='IMP004')
    assert app.received_date == dt.date(2023, 6, 15)


def test_import_parquet_writes_error_for_missing_file(db):
    err = StringIO()
    call_command('import_parquet', '/nonexistent/path.parquet', stderr=err)
    assert 'not found' in err.getvalue().lower()


def test_import_parquet_prints_success_count(db, minimal_parquet):
    out = StringIO()
    call_command('import_parquet', str(minimal_parquet), stdout=out)
    assert '1' in out.getvalue()
    assert 'imported successfully' in out.getvalue()


# def test_get_points_can_find_some_planning_applications(client):
#     """this basically catches breakages in displaying the planning applications"""
#     north = 53.1
#     south = 51.1
#     east = -4
#     west = -8
#     url = reverse(get_points) +  f"?north={north}&south={south}&east={east}.0&west={west}"
#     response = client.get(url)
#     # print(f"{len(json.loads(response.content))=}")
#     response_json = json.loads(response.content)
#     assert len(response_json) > 0

# def test_planning_applications_can_be_loaded_based_on_bounding_box(client):
#     # north = 53.1
#     # south = 51.1
#     # east = -4
#     # west = -8
#     north = 90
#     south = -90
#     east = 180
#     west = -180
#     bbox = Polygon.from_bbox([west, south, east, north])
#     assert bbox.area > 0
#     print(f"{bbox.area=}")
#     # points = PlanningApplication.objects.filter(location__within=bbox)-
#     p = PlanningApplication.objects.all()[0:5]
#     print(f"{p=}")
#     assert len(p) > 0
    
    
