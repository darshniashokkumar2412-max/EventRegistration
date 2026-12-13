import re
from datetime import datetime

from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models
from django.db.models import Q
from django.utils import timezone


def validate_contact_number(value: str) -> str:
    """Validate and normalize a participant contact number."""
    cleaned = value.strip()
    if not re.match(r'^\+?[0-9\s\-()]+$', cleaned):
        raise ValidationError(
            'Contact number may only contain digits, spaces, hyphens, parentheses, and an optional leading +.'
        )
    digits = re.sub(r'\D', '', cleaned)
    if not (7 <= len(digits) <= 15):
        raise ValidationError('Contact number must contain between 7 and 15 digits.')
    return cleaned


class Event(models.Model):
    """Represents an event that participants can register for."""

    event_name = models.CharField(max_length=200)
    description = models.TextField()
    event_date = models.DateField()
    event_time = models.TimeField()
    venue = models.CharField(max_length=255)
    maximum_capacity = models.PositiveIntegerField(validators=[MinValueValidator(1)])
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['event_date', 'event_time', 'id']
        constraints = [
            models.CheckConstraint(
                condition=Q(maximum_capacity__gte=1),
                name='event_maximum_capacity_gte_1',
            ),
        ]

    def __str__(self) -> str:
        return f'{self.event_name} ({self.event_date})'

    @property
    def registered_count(self) -> int:
        """Return the number of confirmed registrations for this event."""
        return self.registrations.filter(status=Registration.Status.CONFIRMED).count()

    @property
    def available_seats(self) -> int:
        """Return the number of remaining seats for this event."""
        return max(0, self.maximum_capacity - self.registered_count)

    @property
    def is_full(self) -> bool:
        """Return True when the event has no available seats."""
        return self.available_seats == 0

    @property
    def is_past(self) -> bool:
        """Return True when the event date and time are in the past."""
        event_dt = datetime.combine(self.event_date, self.event_time)
        aware_dt = timezone.make_aware(event_dt, timezone.get_current_timezone())
        return aware_dt < timezone.now()

    def clean(self) -> None:
        super().clean()
        if self.event_name:
            self.event_name = self.event_name.strip()
        if self.venue:
            self.venue = self.venue.strip()
        if self.description:
            self.description = self.description.strip()
        if self.pk and self.maximum_capacity is not None:
            confirmed = self.registered_count
            if self.maximum_capacity < confirmed:
                raise ValidationError(
                    {
                        'maximum_capacity': (
                            f'Maximum capacity cannot be less than the current confirmed '
                            f'registrations ({confirmed}).'
                        )
                    }
                )


class Registration(models.Model):
    """Represents a participant's registration for a specific event."""

    class Status(models.TextChoices):
        CONFIRMED = 'confirmed', 'Confirmed'
        CANCELLED = 'cancelled', 'Cancelled'

    participant_name = models.CharField(max_length=150)
    email = models.EmailField(max_length=254)
    contact_number = models.CharField(max_length=20, validators=[validate_contact_number])
    event = models.ForeignKey(
        Event,
        on_delete=models.CASCADE,
        related_name='registrations',
    )
    registered_at = models.DateTimeField(auto_now_add=True)
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.CONFIRMED,
    )

    class Meta:
        ordering = ['-registered_at', '-id']
        constraints = [
            models.UniqueConstraint(
                fields=['event', 'email'],
                condition=Q(status='confirmed'),
                name='unique_confirmed_registration_per_event_email',
            ),
        ]

    def __str__(self) -> str:
        return f'{self.participant_name} - {self.event.event_name} ({self.status})'

    def clean(self) -> None:
        super().clean()
        if self.participant_name:
            self.participant_name = self.participant_name.strip()
        if self.email:
            self.email = self.email.strip().lower()
        if self.contact_number:
            self.contact_number = validate_contact_number(self.contact_number)

        if self.event_id and self.status == self.Status.CONFIRMED:
            is_new = self.pk is None
            was_cancelled = (
                not is_new
                and Registration.objects.filter(pk=self.pk, status=self.Status.CANCELLED).exists()
            )
            if is_new or was_cancelled:
                if self.event.is_past:
                    raise ValidationError({'event': 'Registration is not allowed for past events.'})
                if self.event.available_seats <= 0:
                    raise ValidationError({'event': 'This event has reached its maximum capacity.'})
                duplicate_exists = (
                    Registration.objects.filter(
                        event=self.event,
                        email__iexact=self.email,
                        status=self.Status.CONFIRMED,
                    )
                    .exclude(pk=self.pk)
                    .exists()
                )
                if duplicate_exists:
                    raise ValidationError(
                        {'email': 'This email is already registered for this event.'}
                    )

    def save(self, *args, **kwargs):
        if self.email:
            self.email = self.email.strip().lower()
        if self.participant_name:
            self.participant_name = self.participant_name.strip()
        if self.contact_number:
            self.contact_number = self.contact_number.strip()
        super().save(*args, **kwargs)
