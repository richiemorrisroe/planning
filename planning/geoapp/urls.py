from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('accounts/signup/', views.signup, name='signup'),
    path('api/points', views.get_points, name='get_points'),
    path('api/geocode/', views.geocode_view, name='geocode'),
    path('api/application/<int:pk>/toggle_save/', views.toggle_save_application, name='toggle_save_application'),
    path('application/<int:pk>/', views.PlanningApplicationDetailView.as_view(), name='application_detail'),
]
