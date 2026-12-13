from django import forms

from .models import Event, Registration


class EventForm(forms.ModelForm):
    """Form for creating and updating events in the web interface."""

    class Meta:
        model = Event
        fields = [
            'event_name',
            'description',
            'event_date',
            'event_time',
            'venue',
            'maximum_capacity',
        ]
        widgets = {
            'event_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. Tech Career Summit'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Describe the event...'}),
            'event_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'event_time': forms.TimeInput(attrs={'class': 'form-control', 'type': 'time'}),
            'venue': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. Main Auditorium'}),
            'maximum_capacity': forms.NumberInput(attrs={'class': 'form-control', 'min': 1}),
        }


class RegistrationForm(forms.ModelForm):
    """Form for participants to register for an event via the web interface."""

    class Meta:
        model = Registration
        fields = ['participant_name', 'email', 'contact_number']
        widgets = {
            'participant_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Full Name'}),
            'email': forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'you@example.com'}),
            'contact_number': forms.TextInput(attrs={'class': 'form-control', 'placeholder': '+1 555-123-4567'}),
        }
