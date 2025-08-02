import json # To parse GeoJSON output
import requests

from django.contrib.gis.db.models.functions import AsGeoJSON
from django.contrib.gis.geos import Polygon, GEOSException
from django.http import JsonResponse, HttpResponseBadRequest
from django.shortcuts import render, redirect
from django.contrib.auth import login
from django.views.generic import DetailView

from .forms import SignUpForm
from .models import PlanningApplication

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


def signup_view(request):
    if request.method == 'POST':
        form = SignUpForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            return redirect('home')
    else:
        form = SignUpForm()
    return render(request, 'geoapp/signup.html', {'form': form})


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
