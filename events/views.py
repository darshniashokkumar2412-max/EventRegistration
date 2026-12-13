from django.contrib import messages
from django.db import transaction
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST
from rest_framework import generics, status
from rest_framework.exceptions import ValidationError as DRFValidationError
from rest_framework.response import Response

from .forms import EventForm, RegistrationForm
from .models import Event, Registration
from .serializers import EventSerializer, RegistrationSerializer


# ---------------------------------------------------------------------------
# REST API Views
# ---------------------------------------------------------------------------


class EventListCreateAPIView(generics.ListCreateAPIView):
    """List all events or create a new event."""

    serializer_class = EventSerializer

    def get_queryset(self):
        queryset = Event.objects.all()
        search = self.request.query_params.get('search')
        upcoming = self.request.query_params.get('upcoming')

        if search:
            queryset = queryset.filter(
                Q(event_name__icontains=search)
                | Q(venue__icontains=search)
                | Q(description__icontains=search)
            )
        if upcoming and upcoming.lower() == 'true':
            queryset = queryset.filter(event_date__gte=timezone.localdate())
        return queryset


class EventRetrieveUpdateDestroyAPIView(generics.RetrieveUpdateDestroyAPIView):
    """Retrieve, update, or delete an individual event."""

    queryset = Event.objects.all()
    serializer_class = EventSerializer

    def destroy(self, request, *args, **kwargs):
        event = self.get_object()
        event_name = event.event_name
        event.delete()
        return Response(
            {'message': f"Event '{event_name}' deleted successfully."},
            status=status.HTTP_200_OK,
        )


class EventRegistrationsListAPIView(generics.ListAPIView):
    """List all registrations for a specific event."""

    serializer_class = RegistrationSerializer

    def get_queryset(self):
        event = get_object_or_404(Event, pk=self.kwargs['pk'])
        queryset = event.registrations.select_related('event').all()
        reg_status = self.request.query_params.get('status')
        if reg_status:
            queryset = queryset.filter(status=reg_status.lower())
        return queryset


class RegistrationListCreateAPIView(generics.ListCreateAPIView):
    """List all registrations (with optional filters) or create a registration."""

    serializer_class = RegistrationSerializer

    def get_queryset(self):
        queryset = Registration.objects.select_related('event').all()
        event_id = self.request.query_params.get('event')
        email = self.request.query_params.get('email')
        reg_status = self.request.query_params.get('status')

        if event_id:
            if not event_id.isdigit():
                raise DRFValidationError({'event': 'Invalid event ID format.'})
            queryset = queryset.filter(event_id=int(event_id))
        if email:
            queryset = queryset.filter(email__iexact=email.strip())
        if reg_status:
            queryset = queryset.filter(status=reg_status.lower())
        return queryset


class RegistrationRetrieveDestroyAPIView(generics.RetrieveDestroyAPIView):
    """Retrieve a registration or cancel it (updating available seats)."""

    queryset = Registration.objects.select_related('event').all()
    serializer_class = RegistrationSerializer

    def destroy(self, request, *args, **kwargs):
        with transaction.atomic():
            registration = get_object_or_404(
                Registration.objects.select_for_update().select_related('event'),
                pk=self.kwargs['pk'],
            )
            if registration.status == Registration.Status.CANCELLED:
                return Response(
                    {'detail': 'Registration is already cancelled.'},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            registration.status = Registration.Status.CANCELLED
            registration.save(update_fields=['status'])

        serializer = self.get_serializer(registration)
        return Response(
            {
                'message': 'Registration cancelled successfully.',
                'registration': serializer.data,
                'available_seats': registration.event.available_seats,
            },
            status=status.HTTP_200_OK,
        )


# ---------------------------------------------------------------------------
# Web Interface Views (Bootstrap UI)
# ---------------------------------------------------------------------------


def event_list_view(request):
    """Display all events with optional search filtering."""
    query = request.GET.get('q', '').strip()
    events = Event.objects.all()
    if query:
        events = events.filter(
            Q(event_name__icontains=query)
            | Q(venue__icontains=query)
            | Q(description__icontains=query)
        )
    return render(
        request,
        'events/event_list.html',
        {'events': events, 'query': query},
    )


def event_detail_view(request, pk):
    """Display event details, registration form, and event registrations."""
    event = get_object_or_404(Event, pk=pk)

    if request.method == 'POST':
        form = RegistrationForm(request.POST)
        if form.is_valid():
            serializer = RegistrationSerializer(
                data={
                    'participant_name': form.cleaned_data['participant_name'],
                    'email': form.cleaned_data['email'],
                    'contact_number': form.cleaned_data['contact_number'],
                    'event': event.pk,
                }
            )
            if serializer.is_valid():
                serializer.save()
                messages.success(
                    request,
                    f"Successfully registered for '{event.event_name}'.",
                )
                return redirect('event-detail', pk=event.pk)

            for field, errors in serializer.errors.items():
                for err in errors:
                    if field in form.fields:
                        form.add_error(field, err)
                    else:
                        form.add_error(None, err)
    else:
        form = RegistrationForm()

    registrations = event.registrations.all()
    return render(
        request,
        'events/event_detail.html',
        {
            'event': event,
            'form': form,
            'registrations': registrations,
        },
    )


def event_create_view(request):
    """Create a new event via the web interface."""
    if request.method == 'POST':
        form = EventForm(request.POST)
        if form.is_valid():
            event = form.save()
            messages.success(request, f"Event '{event.event_name}' created successfully.")
            return redirect('event-detail', pk=event.pk)
    else:
        form = EventForm()
    return render(
        request,
        'events/event_form.html',
        {'form': form, 'title': 'Create Event', 'submit_label': 'Create Event'},
    )


def event_update_view(request, pk):
    """Update an existing event via the web interface."""
    event = get_object_or_404(Event, pk=pk)
    if request.method == 'POST':
        form = EventForm(request.POST, instance=event)
        if form.is_valid():
            event = form.save()
            messages.success(request, f"Event '{event.event_name}' updated successfully.")
            return redirect('event-detail', pk=event.pk)
    else:
        form = EventForm(instance=event)
    return render(
        request,
        'events/event_form.html',
        {
            'form': form,
            'event': event,
            'title': f'Edit Event: {event.event_name}',
            'submit_label': 'Save Changes',
        },
    )


@require_POST
def event_delete_view(request, pk):
    """Delete an event via the web interface."""
    event = get_object_or_404(Event, pk=pk)
    event_name = event.event_name
    event.delete()
    messages.success(request, f"Event '{event_name}' deleted successfully.")
    return redirect('event-list')


def registration_list_view(request):
    """View all registrations with optional email and event filters."""
    email_query = request.GET.get('email', '').strip()
    event_id = request.GET.get('event', '').strip()
    registrations = Registration.objects.select_related('event').all()

    if email_query:
        registrations = registrations.filter(email__icontains=email_query)
    if event_id.isdigit():
        registrations = registrations.filter(event_id=int(event_id))

    events = Event.objects.all()
    return render(
        request,
        'events/registration_list.html',
        {
            'registrations': registrations,
            'events': events,
            'email_query': email_query,
            'selected_event': event_id,
        },
    )


@require_POST
def cancel_registration_view(request, pk):
    """Cancel a registration from the web interface and restore seat availability."""
    with transaction.atomic():
        registration = get_object_or_404(
            Registration.objects.select_for_update().select_related('event'),
            pk=pk,
        )
        if registration.status == Registration.Status.CANCELLED:
            messages.info(request, 'This registration is already cancelled.')
        else:
            registration.status = Registration.Status.CANCELLED
            registration.save(update_fields=['status'])
            messages.success(
                request,
                f"Registration for '{registration.event.event_name}' cancelled. "
                f'Available seats: {registration.event.available_seats}.',
            )

    next_url = request.POST.get('next')
    if next_url and next_url.startswith('/'):
        return redirect(next_url)
    return redirect('registration-list')
