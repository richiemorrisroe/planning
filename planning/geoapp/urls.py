from django.urls import path
from . import views
from django.contrib.auth import views as auth_views
from .forms import LoginForm

urlpatterns = [
    path('', views.home, name='home'),
    path('saved/', views.SavedApplicationsListView.as_view(), name='saved_applications'),
    path('signup/', views.signup_view, name='signup'),
    path('login/', auth_views.LoginView.as_view(template_name='geoapp/login.html', authentication_form=LoginForm), name='login'),
    path('logout/', auth_views.LogoutView.as_view(), name='logout'),
    path('api/points', views.get_points, name='get_points'),
    path('api/geocode/', views.geocode_view, name='geocode'),
    path('api/set_home_location/', views.set_home_location, name='set_home_location'),
    path('api/get_nearby_applications/', views.get_nearby_applications, name='get_nearby_applications'),
    path('api/save_application/<int:pk>/', views.toggle_save_application, name='save_application'),
    path('application/<int:pk>/', views.PlanningApplicationDetailView.as_view(), name='application_detail'),
]
