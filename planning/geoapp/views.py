import json  # To parse GeoJSON output
import requests

from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.gis.db.models.functions import AsGeoJSON
from django.contrib.gis.geos import GEOSException, Point, Polygon
from django.contrib.gis.measure import D
from django.db.models import Exists, OuterRef
from django.http import HttpResponseBadRequest, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.generic import DetailView, ListView

from .forms import SignUpForm
from .models import PlanningApplication, UserProfile

def home(request):
    context = {}
    if request.user.is_authenticated and hasattr(request.user, 'profile'):
        profile = request.user.profile
        if profile.home_location:
            context['home_location'] = {
                'lat': profile.home_location.y,
                'lon': profile.home_location.x,
            }
    return render(request, 'geoapp/map.html', context)

def get_points(request):
    try:
        north = float(request.GET.get('north'))
        south = float(request.GET.get('south'))
        east = float(request.GET.get('east'))
        west = float(request.GET.get('west'))

    except (TypeError, ValueError):
        return HttpResponseBadRequest("Missing or invalid bounding box parameters (north, south, east, west).")

    try:
        zoom = int(request.GET.get('zoom', 13))
    except (TypeError, ValueError):
        zoom = 13

    CLUSTER_ZOOM_THRESHOLD = 13

    if zoom < CLUSTER_ZOOM_THRESHOLD:
        grid_size = 360.0 / (4 * (2 ** zoom))
        from django.db import connection
        with connection.cursor() as cursor:
            cursor.execute("""
                SELECT
                    ST_AsGeoJSON(ST_Centroid(ST_Collect(location))) AS centroid,
                    COUNT(*) AS count
                FROM geoapp_planningapplication
                WHERE location && ST_MakeEnvelope(%s, %s, %s, %s, 4326)
                GROUP BY ST_SnapToGrid(location, %s)
            """, [west, south, east, north, grid_size])
            rows = cursor.fetchall()

        clusters = []
        for row in rows:
            print(f"{row[1]=}")
            geojson = json.loads(row[0])
            lon, lat = geojson['coordinates']
            clusters.append({
                'latitude': lat,
                'longitude': lon,
                'count': row[1],
                'is_cluster': True,
            })
        print("{clusters=}")
        return JsonResponse(clusters, safe=False)

    # Create a bounding box polygon
    try:
        bbox = Polygon.from_bbox(( west, south,  east, north))
        bbox.srid = 4326 # Ensure WGS84
    except GEOSException as e:
         return HttpResponseBadRequest(f"Invalid bounding box coordinates: {e}")

    # Filter points within the bounding box using spatial lookup
    points_qs = PlanningApplication.objects.filter(location__within=bbox)

    # Annotate if the user has saved the application
    value_fields = [
        "pk", "location_geojson", "application_number", "application_status",
        "decision", "development_address",
    ]
    if request.user.is_authenticated:
        saved_subquery = request.user.saved_applications.filter(pk=OuterRef("pk"))
        points_qs = points_qs.annotate(is_saved=Exists(saved_subquery))
        value_fields.append("is_saved")

    # Use AsGeoJSON to simplify serialization later
    points_qs = points_qs.annotate(location_geojson=AsGeoJSON("location"))

    # points = points_qs.values(*value_fields)[:1000]
    points = points_qs.values(*value_fields)

    # Convert queryset to list and format output
    formatted_points = []
    for point in points:
        try:
            # Parse the GeoJSON string to extract coordinates
            geojson_data = json.loads(point["location_geojson"])
            coordinates = geojson_data.get("coordinates")
            if coordinates and len(coordinates) == 2:
                longitude, latitude = coordinates  # GeoJSON is [lon, lat]
            else:
                # Skip points with invalid GeoJSON or coordinates
                continue
        except (json.JSONDecodeError, TypeError):
            # Skip points where GeoJSON parsing fails
            continue

        formatted_points.append(
            {
                "latitude": latitude,
                "longitude": longitude,
                "ApplicationNumber": point["application_number"],
                "ApplicationStatus": point["application_status"],
                "Decision": point["decision"],
                "DevelopmentAddress": point["development_address"],
                "pk": point["pk"],
                "is_saved": point.get("is_saved", False),
            }
        )

    return JsonResponse(formatted_points, safe=False)


@login_required
def set_home_location(request):
    if request.method == "POST":
        data = json.loads(request.body)
        lat = data.get('lat')
        lon = data.get('lon')

        if lat is None or lon is None:
            return HttpResponseBadRequest("Missing lat/lon.")

        profile, created = UserProfile.objects.get_or_create(user=request.user)
        profile.home_location = Point(lon, lat, srid=4326)
        profile.save()

        return JsonResponse({"status": "ok", "message": "Home location saved."})
    return HttpResponseBadRequest("Only POST method is allowed.")


@login_required
def get_nearby_applications(request):
    try:
        profile = request.user.profile
        if not profile.home_location:
            return JsonResponse({'error': 'Home location not set.'}, status=400)
    except UserProfile.DoesNotExist:
        return JsonResponse({'error': 'Home location not set.'}, status=400)

    home_point = profile.home_location
    radius_km = 1

    points_qs = PlanningApplication.objects.filter(
        location__distance_lte=(home_point, D(km=radius_km))
    )

    # Annotate and serialize... similar to get_points
    value_fields = [
        "pk", "location_geojson", "application_number", "application_status",
        "decision", "development_address",
    ]
    if request.user.is_authenticated:
        saved_subquery = request.user.saved_applications.filter(pk=OuterRef("pk"))
        points_qs = points_qs.annotate(is_saved=Exists(saved_subquery))
        value_fields.append("is_saved")

    points_qs = points_qs.annotate(location_geojson=AsGeoJSON("location"))
    points = points_qs.values(*value_fields)

    formatted_points = []
    for point in points:
        try:
            geojson_data = json.loads(point["location_geojson"])
            coordinates = geojson_data.get("coordinates")
            if coordinates and len(coordinates) == 2:
                longitude, latitude = coordinates
            else:
                continue
        except (json.JSONDecodeError, TypeError):
            continue

        formatted_points.append(
            {
                "latitude": latitude,
                "longitude": longitude,
                "ApplicationNumber": point["application_number"],
                "ApplicationStatus": point["application_status"],
                "Decision": point["decision"],
                "DevelopmentAddress": point["development_address"],
                "pk": point["pk"],
                "is_saved": point.get("is_saved", False),
            }
        )

    return JsonResponse(formatted_points, safe=False)


@login_required
def toggle_save_application(request, pk):
    application = get_object_or_404(PlanningApplication, pk=pk)
    if request.method == "POST":
        if application in request.user.saved_applications.all():
            request.user.saved_applications.remove(application)
            saved = False
        else:
            request.user.saved_applications.add(application)
            saved = True
        return JsonResponse({"status": "ok", "saved": saved})
    return HttpResponseBadRequest("Only POST method is allowed.")


def signup_view(request):
    if request.method == "POST":
        form = SignUpForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            return redirect('home')
    else:
        form = SignUpForm()
    return render(request, 'geoapp/signup.html', {'form': form})


class SavedApplicationsListView(LoginRequiredMixin, ListView):
    model = PlanningApplication
    template_name = 'geoapp/saved_applications.html'
    context_object_name = 'applications'

    def get_queryset(self):
        return self.request.user.saved_applications.all()


class PlanningApplicationDetailView(DetailView):
    model = PlanningApplication
    template_name = 'geoapp/planningapplication_detail.html'
    context_object_name = 'application' # Optional: Use 'application' instead of 'object' in the template

# Create your views here.

def geocode_view(request):
    address = request.GET.get('q')
    if not address:
        return JsonResponse({'error': 'No address provided'}, status=400)

    # Use Nominatim API to geocode the address
    # See usage policy: https://operations.osmfoundation.org/policies/nominatim/
    url = 'https://nominatim.openstreetmap.org/search'
    params = {
        'q': f"{address}, Ireland",  # Bias results to Ireland
        'format': 'json',
        'limit': 1
    }
    headers = {'User-Agent': 'PlanningApp/1.0'} # Nominatim requires a User-Agent

    try:
        response = requests.get(url, params=params, headers=headers)
        response.raise_for_status()
        data = response.json()

        if data:
            location = data[0]
            return JsonResponse({'lat': location['lat'], 'lon': location['lon']})
        else:
            return JsonResponse({'error': 'Location not found'}, status=404)

    except requests.exceptions.RequestException:
        return JsonResponse({'error': 'Geocoding service unavailable'}, status=503)
