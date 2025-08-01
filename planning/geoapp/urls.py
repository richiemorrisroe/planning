from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('api/points', views.get_points, name='get_points'),
    path('api/geocode/', views.geocode_view, name='geocode'),
    path('application/<int:pk>/', views.PlanningApplicationDetailView.as_view(), name='application_detail'),
    path('api/register/', views.register_view, name='register'),
    path('api/login/', views.login_view, name='login'),
    path('api/logout/', views.logout_view, name='logout'),
    path('api/applications/<int:pk>/save/', views.save_application_view, name='save_application'),
    path('api/applications/saved/', views.list_saved_applications_view, name='list_saved_applications'),
]
