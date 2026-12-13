from django.contrib import admin

from .models import Event, Registration


class RegistrationInline(admin.TabularInline):
    """Inline display of registrations inside the Event admin detail page."""

    model = Registration
    extra = 0
    fields = ('participant_name', 'email', 'contact_number', 'status', 'registered_at')
    readonly_fields = ('registered_at',)


@admin.register(Event)
class EventAdmin(admin.ModelAdmin):
    """Admin configuration for Event model."""

    list_display = (
        'id',
        'event_name',
        'event_date',
        'event_time',
        'venue',
        'maximum_capacity',
        'registered_count',
        'available_seats',
        'created_at',
    )
    list_filter = ('event_date', 'venue')
    search_fields = ('event_name', 'venue', 'description')
    ordering = ('event_date', 'event_time')
    readonly_fields = ('created_at', 'registered_count', 'available_seats')
    inlines = [RegistrationInline]


@admin.action(description='Cancel selected registrations')
def cancel_selected_registrations(modeladmin, request, queryset):
    queryset.filter(status=Registration.Status.CONFIRMED).update(
        status=Registration.Status.CANCELLED
    )


@admin.register(Registration)
class RegistrationAdmin(admin.ModelAdmin):
    """Admin configuration for Registration model."""

    list_display = (
        'id',
        'participant_name',
        'email',
        'contact_number',
        'event',
        'status',
        'registered_at',
    )
    list_filter = ('status', 'event', 'registered_at')
    search_fields = ('participant_name', 'email', 'contact_number', 'event__event_name')
    ordering = ('-registered_at',)
    readonly_fields = ('registered_at',)
    actions = [cancel_selected_registrations]
