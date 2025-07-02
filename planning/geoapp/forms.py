from django import forms
from django.contrib.auth.forms import UserCreationForm
from .models import Person

class SignUpForm(UserCreationForm):
    class Meta(UserCreationForm.Meta):
        model = Person
        fields = ('username', 'email')
