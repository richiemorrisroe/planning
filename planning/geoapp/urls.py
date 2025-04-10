from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('api/points', views.get_points, name='get_points'),
]
