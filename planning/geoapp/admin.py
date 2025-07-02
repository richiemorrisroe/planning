from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import Person

class PersonAdmin(UserAdmin):
    model = Person
    # Add or customize fields shown in the admin
    list_display = ['email', 'username', 'is_staff']

admin.site.register(Person, PersonAdmin)
