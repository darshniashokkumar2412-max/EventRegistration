from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import IntegrityError, transaction
from rest_framework import serializers

from .models import Event, Registration, validate_contact_number


class EventSerializer(serializers.ModelSerializer):
    """Serializer for Event CRUD operations with seat availability metadata."""

    registered_count = serializers.IntegerField(read_only=True)
    available_seats = serializers.IntegerField(read_only=True)
    is_full = serializers.BooleanField(read_only=True)
    is_past = serializers.BooleanField(read_only=True)

    class Meta:
        model = Event
        fields = [
            'id',
            'event_name',
            'description',
            'event_date',
            'event_time',
            'venue',
            'maximum_capacity',
            'registered_count',
            'available_seats',
            'is_full',
            'is_past',
            'created_at',
        ]
        read_only_fields = [
            'id',
            'registered_count',
            'available_seats',
            'is_full',
            'is_past',
            'created_at',
        ]

    def _validate_non_blank(self, value: str, field_label: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise serializers.ValidationError(f'{field_label} cannot be blank.')
        return cleaned

    def validate_event_name(self, value: str) -> str:
        return self._validate_non_blank(value, 'Event name')

    def validate_description(self, value: str) -> str:
        return self._validate_non_blank(value, 'Description')

    def validate_venue(self, value: str) -> str:
        return self._validate_non_blank(value, 'Venue')

    def validate_maximum_capacity(self, value: int) -> int:
        if value < 1:
            raise serializers.ValidationError('Maximum capacity must be at least 1.')
        if self.instance and value < self.instance.registered_count:
            raise serializers.ValidationError(
                f'Maximum capacity cannot be less than current confirmed registrations '
                f'({self.instance.registered_count}).'
            )
        return value


class RegistrationSerializer(serializers.ModelSerializer):
    """Serializer for participant event registrations with business rule validation."""

    event_name = serializers.CharField(source='event.event_name', read_only=True)
    event = serializers.PrimaryKeyRelatedField(
        queryset=Event.objects.all(),
        error_messages={
            'does_not_exist': 'Event with id {pk_value} does not exist.',
            'incorrect_type': 'Invalid event ID format.',
            'required': 'Event ID is required.',
            'null': 'Event ID cannot be null.',
        },
    )

    class Meta:
        model = Registration
        fields = [
            'id',
            'participant_name',
            'email',
            'contact_number',
            'event',
            'event_name',
            'registered_at',
            'status',
        ]
        read_only_fields = ['id', 'event_name', 'registered_at', 'status']
        validators = []

    def validate_participant_name(self, value: str) -> str:
        cleaned = value.strip()
        if len(cleaned) < 2:
            raise serializers.ValidationError('Participant name must be at least 2 characters long.')
        return cleaned

    def validate_email(self, value: str) -> str:
        return value.strip().lower()

    def validate_contact_number(self, value: str) -> str:
        try:
            return validate_contact_number(value)
        except DjangoValidationError as exc:
            raise serializers.ValidationError(exc.messages[0])

    @staticmethod
    def _validate_registration_rules(event: Event, email: str) -> None:
        if event.is_past:
            raise serializers.ValidationError(
                {'event': 'Registration is not allowed for past events.'}
            )
        if Registration.objects.filter(
            event=event,
            email__iexact=email,
            status=Registration.Status.CONFIRMED,
        ).exists():
            raise serializers.ValidationError(
                {'email': 'This email is already registered for this event.'}
            )
        if event.available_seats <= 0:
            raise serializers.ValidationError(
                {'event': 'This event has reached its maximum capacity.'}
            )

    def validate(self, attrs: dict) -> dict:
        self._validate_registration_rules(attrs['event'], attrs['email'])
        return attrs

    def create(self, validated_data: dict) -> Registration:
        with transaction.atomic():
            event = Event.objects.select_for_update().get(pk=validated_data['event'].pk)
            self._validate_registration_rules(event, validated_data['email'])
            try:
                return Registration.objects.create(
                    participant_name=validated_data['participant_name'],
                    email=validated_data['email'],
                    contact_number=validated_data['contact_number'],
                    event=event,
                    status=Registration.Status.CONFIRMED,
                )
            except IntegrityError:
                raise serializers.ValidationError(
                    {'email': 'This email is already registered for this event.'}
                )
