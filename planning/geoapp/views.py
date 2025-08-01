import json # To parse GeoJSON output
import requests

from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.gis.db.models.functions import AsGeoJSON
from django.contrib.gis.geos import Polygon, GEOSException
from django.http import JsonResponse, HttpResponseBadRequest
from django.shortcuts import get_object_or_404, render
from django.views.generic import DetailView

from .models import PlanningApplication, User

def home(request):
    return render(request, 'geoapp/map.html')

def get_points(request):
    try:
        north = float(request.GET.get('north'))
        south = float(request.GET.get('south'))
        east = float(request.GET.get('east'))
        west = float(request.GET.get('west'))
        
    except (TypeError, ValueError):
        return HttpResponseBadRequest("Missing or invalid bounding box parameters (north, south, east, west).")

    # Create a bounding box polygon
    try:
        bbox = Polygon.from_bbox(( west, south,  east, north))
        print(f"{bbox.area=}")
        # bbox = Polygon.from_bbox((south, west, north, east))
        bbox.srid = 4326 # Ensure WGS84
        print(f"{bbox=}")
    except GEOSException as e:
         return HttpResponseBadRequest(f"Invalid bounding box coordinates: {e}")

    # Filter points within the bounding box using spatial lookup
    # Use AsGeoJSON to simplify serialization later
    points = PlanningApplication.objects.filter(
        location__within=bbox
    ).annotate(
        location_geojson=AsGeoJSON('location')
    ).values(
        'pk',
        'location_geojson', # Get location as GeoJSON string
        'application_number',
        'application_status',
        'decision',
        'development_address'
    )[:1000] # Apply limit after filtering and annotation
    print(f"{len(points)=}")
    # Convert queryset to list and format output
    formatted_points = []
    for point in points:
        try:
            # Parse the GeoJSON string to extract coordinates
            geojson_data = json.loads(point['location_geojson'])
            coordinates = geojson_data.get('coordinates')
            if coordinates and len(coordinates) == 2:
                longitude, latitude = coordinates # GeoJSON is [lon, lat]
                print(f"{longitude=}, {latitude=}")
            else:
                # Skip points with invalid GeoJSON or coordinates
                continue
        except (json.JSONDecodeError, TypeError):
             # Skip points where GeoJSON parsing fails
            continue

        formatted_points.append({
            'latitude': latitude,
            'longitude': longitude,
            'ApplicationNumber': point['application_number'],
            'ApplicationStatus': point['application_status'],
            'Decision': point['decision'],
            'DevelopmentAddress': point['development_address'],
            'pk' : point['pk']
        })

    return JsonResponse(formatted_points, safe=False)


class PlanningApplicationDetailView(DetailView):
    model = PlanningApplication
    template_name = 'geoapp/planningapplication_detail.html'
    context_object_name = 'application' # Optional: Use 'application' instead of 'object' in the template

# Create your views here.

def register_view(request):
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
        except json.JSONDecodeError:
            return JsonResponse({'error': 'Invalid JSON'}, status=400)
        email = data.get('email')
        password = data.get('password')
        if not email or not password:
            return JsonResponse({'error': 'Email and password are required.'}, status=400)
        
        if User.objects.filter(email=email).exists():
            return JsonResponse({'error': 'User with this email already exists.'}, status=400)
        
        User.objects.create_user(email=email, password=password)
        return JsonResponse({'status': 'ok', 'message': 'User created successfully.'}, status=201)
        
    return HttpResponseBadRequest("Only POST method is allowed.")


def login_view(request):
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
        except json.JSONDecodeError:
            return JsonResponse({'error': 'Invalid JSON'}, status=400)
        email = data.get('email')
        password = data.get('password')
        user = authenticate(request, username=email, password=password)
        if user is not None:
            login(request, user)
            return JsonResponse({'status': 'ok', 'message': 'Logged in successfully.'})
        else:
            return JsonResponse({'error': 'Invalid credentials.'}, status=401)
    return HttpResponseBadRequest("Only POST method is allowed.")


def logout_view(request):
    if request.method == 'POST':
        logout(request)
        return JsonResponse({'status': 'ok', 'message': 'Logged out successfully.'})
    return HttpResponseBadRequest("Only POST method is allowed.")


@login_required
def save_application_view(request, pk):
    if request.method == 'POST':
        application = get_object_or_404(PlanningApplication, pk=pk)
        
        if application in request.user.saved_applications.all():
            request.user.saved_applications.remove(application)
            return JsonResponse({'status': 'unsaved', 'application_id': pk})
        else:
            request.user.saved_applications.add(application)
            return JsonResponse({'status': 'saved', 'application_id': pk})
            
    return HttpResponseBadRequest("Only POST method is allowed.")


@login_required
def list_saved_applications_view(request):
    saved_applications = request.user.saved_applications.all()
    data = [{
        'pk': app.pk,
        'application_number': app.application_number,
        'development_address': app.development_address
    } for app in saved_applications]
    return JsonResponse(data, safe=False)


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
