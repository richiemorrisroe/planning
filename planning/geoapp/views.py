import json # To parse GeoJSON output
import requests

from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.gis.db.models.functions import AsGeoJSON
from django.contrib.gis.geos import Polygon, GEOSException
from django.http import JsonResponse, HttpResponseBadRequest
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST
from django.views.generic import DetailView

from .forms import SignUpForm
from .models import PlanningApplication

def signup(request):
    if request.method == 'POST':
        form = SignUpForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            return redirect('home')
    else:
        form = SignUpForm()
    return render(request, 'registration/signup.html', {'form': form})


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
        bbox.srid = 4326 # Ensure WGS84
    except GEOSException as e:
         return HttpResponseBadRequest(f"Invalid bounding box coordinates: {e}")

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
    )[:1000]

    saved_pks = []
    if request.user.is_authenticated:
        saved_pks = set(request.user.saved_applications.values_list('pk', flat=True))

    formatted_points = []
    for point in points:
        try:
            # Parse the GeoJSON string to extract coordinates
            geojson_data = json.loads(point['location_geojson'])
            coordinates = geojson_data.get('coordinates')
            if coordinates and len(coordinates) == 2:
                longitude, latitude = coordinates # GeoJSON is [lon, lat]
            else:
                continue
        except (json.JSONDecodeError, TypeError):
            continue

        formatted_points.append({
            'latitude': latitude,
            'longitude': longitude,
            'ApplicationNumber': point['application_number'],
            'ApplicationStatus': point['application_status'],
            'Decision': point['decision'],
            'DevelopmentAddress': point['development_address'],
            'pk' : point['pk'],
            'is_saved': point['pk'] in saved_pks
        })

    return JsonResponse(formatted_points, safe=False)


@login_required
@require_POST
def toggle_save_application(request, pk):
    try:
        application = PlanningApplication.objects.get(pk=pk)
        user = request.user
        
        if application in user.saved_applications.all():
            user.saved_applications.remove(application)
            saved = False
        else:
            user.saved_applications.add(application)
            saved = True
            
        return JsonResponse({'status': 'ok', 'saved': saved})

    except PlanningApplication.DoesNotExist:
        return JsonResponse({'status': 'error', 'message': 'Application not found'}, status=404)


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
