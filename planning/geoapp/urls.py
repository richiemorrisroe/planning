from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('api/points', views.get_points, name='get_points'),
    path('application/<int:pk>/', views.PlanningApplicationDetailView.as_view(), name='application_detail'),
]
