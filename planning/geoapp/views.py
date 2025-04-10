from django.shortcuts import render
from django.http import JsonResponse
from .models import PlanningApplication

def home(request):
    return render(request, 'geoapp/map.html')

def get_points(request):
    north = float(request.GET.get('north'))
    south = float(request.GET.get('south'))
    east = float(request.GET.get('east'))
    west = float(request.GET.get('west'))
    
    points = PlanningApplication.objects.filter(
        latitude__gte=south,
        latitude__lte=north,
        longitude__gte=west,
        longitude__lte=east
    )[:1000].values(
        'latitude', 
        'longitude', 
        'application_number',
        'application_status',
        'decision',
        'development_address'
    )
    
    # Convert to the expected format
    formatted_points = [{
        'latitude': point['latitude'],
        'longitude': point['longitude'],
        'ApplicationNumber': point['application_number'],
        'ApplicationStatus': point['application_status'],
        'Decision': point['decision'],
        'DevelopmentAddress': point['development_address']
    } for point in points]
    
    return JsonResponse(formatted_points, safe=False)

# Create your views here.
