from datetime import date, time, timedelta

from django.contrib import admin
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from .models import Event, Registration


class EventAPITests(APITestCase):
    """Tests for Event REST API endpoints."""

    def setUp(self):
        self.future_date = timezone.localdate() + timedelta(days=7)
        self.event = Event.objects.create(
            event_name='Python Backend Workshop',
            description='Hands-on Django and DRF session.',
            event_date=self.future_date,
            event_time=time(10, 0),
            venue='Main Auditorium',
            maximum_capacity=2,
        )

    def test_create_event_success(self):
        payload = {
            'event_name': 'API Design Bootcamp',
            'description': 'Learn RESTful best practices.',
            'event_date': (timezone.localdate() + timedelta(days=14)).isoformat(),
            'event_time': '14:30:00',
            'venue': 'Room 101',
            'maximum_capacity': 50,
        }
        response = self.client.post('/api/events/', payload, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Event.objects.count(), 2)
        self.assertEqual(response.data['event_name'], 'API Design Bootcamp')
        self.assertEqual(response.data['available_seats'], 50)
        self.assertEqual(response.data['registered_count'], 0)

    def test_create_event_missing_or_invalid_fields(self):
        response = self.client.post(
            '/api/events/',
            {'event_name': 'Incomplete Event', 'maximum_capacity': 0},
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('maximum_capacity', response.data)
        self.assertIn('description', response.data)
        self.assertIn('event_date', response.data)

    def test_list_events(self):
        response = self.client.get('/api/events/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]['event_name'], 'Python Backend Workshop')
        self.assertEqual(response.data[0]['available_seats'], 2)

    def test_retrieve_event_detail_and_not_found(self):
        response = self.client.get(f'/api/events/{self.event.id}/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['venue'], 'Main Auditorium')

        missing = self.client.get('/api/events/99999/')
        self.assertEqual(missing.status_code, status.HTTP_404_NOT_FOUND)

    def test_update_event_put(self):
        payload = {
            'event_name': 'Python Backend Workshop Updated',
            'description': 'Updated description.',
            'event_date': (timezone.localdate() + timedelta(days=10)).isoformat(),
            'event_time': '11:00:00',
            'venue': 'Conference Hall B',
            'maximum_capacity': 10,
        }
        response = self.client.put(f'/api/events/{self.event.id}/', payload, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.event.refresh_from_db()
        self.assertEqual(self.event.event_name, 'Python Backend Workshop Updated')
        self.assertEqual(self.event.venue, 'Conference Hall B')
        self.assertEqual(self.event.maximum_capacity, 10)

    def test_update_event_capacity_below_confirmed_fails(self):
        for idx in range(2):
            Registration.objects.create(
                participant_name=f'User {idx}',
                email=f'user{idx}@example.com',
                contact_number='1234567890',
                event=self.event,
            )
        response = self.client.patch(
            f'/api/events/{self.event.id}/',
            {'maximum_capacity': 1},
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('maximum_capacity', response.data)

    def test_delete_event(self):
        response = self.client.delete(f'/api/events/{self.event.id}/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertFalse(Event.objects.filter(pk=self.event.id).exists())


class RegistrationAPITests(APITestCase):
    """Tests for Registration REST API endpoints and business validations."""

    def setUp(self):
        self.future_date = timezone.localdate() + timedelta(days=5)
        self.past_date = timezone.localdate() - timedelta(days=3)

        self.event = Event.objects.create(
            event_name='Cloud Architecture Talk',
            description='Deep dive into cloud systems.',
            event_date=self.future_date,
            event_time=time(15, 0),
            venue='Tech Hub',
            maximum_capacity=2,
        )
        self.past_event = Event.objects.create(
            event_name='Legacy Systems Meetup',
            description='Past meetup.',
            event_date=self.past_date,
            event_time=time(9, 0),
            venue='Old Hall',
            maximum_capacity=10,
        )

    def test_successful_registration_updates_available_seats(self):
        payload = {
            'participant_name': 'Alice Johnson',
            'email': 'Alice@Example.com',
            'contact_number': '+1 555-234-5678',
            'event': self.event.id,
        }
        response = self.client.post('/api/registrations/', payload, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['email'], 'alice@example.com')
        self.assertEqual(response.data['status'], Registration.Status.CONFIRMED)
        self.assertEqual(self.event.available_seats, 1)

    def test_duplicate_registration_prevented_case_insensitive(self):
        payload = {
            'participant_name': 'Alice Johnson',
            'email': 'alice@example.com',
            'contact_number': '9876543210',
            'event': self.event.id,
        }
        first = self.client.post('/api/registrations/', payload, format='json')
        self.assertEqual(first.status_code, status.HTTP_201_CREATED)

        duplicate_payload = {
            'participant_name': 'Alice J.',
            'email': 'ALICE@example.com',
            'contact_number': '9876543210',
            'event': self.event.id,
        }
        second = self.client.post('/api/registrations/', duplicate_payload, format='json')
        self.assertEqual(second.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('email', second.data)

    def test_capacity_validation_prevents_overbooking(self):
        self.client.post(
            '/api/registrations/',
            {
                'participant_name': 'User One',
                'email': 'one@example.com',
                'contact_number': '1112223333',
                'event': self.event.id,
            },
            format='json',
        )
        self.client.post(
            '/api/registrations/',
            {
                'participant_name': 'User Two',
                'email': 'two@example.com',
                'contact_number': '2223334444',
                'event': self.event.id,
            },
            format='json',
        )
        self.assertEqual(self.event.available_seats, 0)

        overbook = self.client.post(
            '/api/registrations/',
            {
                'participant_name': 'User Three',
                'email': 'three@example.com',
                'contact_number': '3334445555',
                'event': self.event.id,
            },
            format='json',
        )
        self.assertEqual(overbook.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('event', overbook.data)

    def test_past_event_registration_rejected(self):
        response = self.client.post(
            '/api/registrations/',
            {
                'participant_name': 'Late User',
                'email': 'late@example.com',
                'contact_number': '4445556666',
                'event': self.past_event.id,
            },
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('event', response.data)

    def test_invalid_event_id_and_missing_fields(self):
        invalid_event = self.client.post(
            '/api/registrations/',
            {
                'participant_name': 'Test User',
                'email': 'test@example.com',
                'contact_number': '1234567890',
                'event': 99999,
            },
            format='json',
        )
        self.assertEqual(invalid_event.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('event', invalid_event.data)

        missing = self.client.post('/api/registrations/', {}, format='json')
        self.assertEqual(missing.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('participant_name', missing.data)
        self.assertIn('email', missing.data)
        self.assertIn('contact_number', missing.data)
        self.assertIn('event', missing.data)

    def test_invalid_contact_number_rejected(self):
        response = self.client.post(
            '/api/registrations/',
            {
                'participant_name': 'Test User',
                'email': 'test@example.com',
                'contact_number': 'abc',
                'event': self.event.id,
            },
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('contact_number', response.data)

    def test_list_and_filter_registrations_and_detail(self):
        reg = Registration.objects.create(
            participant_name='Bob Smith',
            email='bob@example.com',
            contact_number='9876543210',
            event=self.event,
        )
        all_resp = self.client.get('/api/registrations/')
        self.assertEqual(all_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(len(all_resp.data), 1)

        by_event = self.client.get(f'/api/events/{self.event.id}/registrations/')
        self.assertEqual(by_event.status_code, status.HTTP_200_OK)
        self.assertEqual(len(by_event.data), 1)

        detail = self.client.get(f'/api/registrations/{reg.id}/')
        self.assertEqual(detail.status_code, status.HTTP_200_OK)
        self.assertEqual(detail.data['participant_name'], 'Bob Smith')

    def test_cancel_registration_restores_seat_and_allows_re_registration(self):
        reg = Registration.objects.create(
            participant_name='Bob Smith',
            email='bob@example.com',
            contact_number='9876543210',
            event=self.event,
        )
        self.assertEqual(self.event.available_seats, 1)

        cancel_resp = self.client.delete(f'/api/registrations/{reg.id}/')
        self.assertEqual(cancel_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(cancel_resp.data['registration']['status'], Registration.Status.CANCELLED)
        self.assertEqual(cancel_resp.data['available_seats'], 2)
        self.assertEqual(self.event.available_seats, 2)

        # Cancelling again should return 400 Bad Request
        second_cancel = self.client.delete(f'/api/registrations/{reg.id}/')
        self.assertEqual(second_cancel.status_code, status.HTTP_400_BAD_REQUEST)

        # Participant can re-register after cancelling
        re_reg = self.client.post(
            '/api/registrations/',
            {
                'participant_name': 'Bob Smith',
                'email': 'bob@example.com',
                'contact_number': '9876543210',
                'event': self.event.id,
            },
            format='json',
        )
        self.assertEqual(re_reg.status_code, status.HTTP_201_CREATED)
        self.assertEqual(self.event.available_seats, 1)


class WebUIAndAdminTests(TestCase):
    """Tests for Bootstrap web views and Django Admin registration."""

    def setUp(self):
        self.event = Event.objects.create(
            event_name='Django Community Night',
            description='Networking and talks.',
            event_date=timezone.localdate() + timedelta(days=3),
            event_time=time(18, 0),
            venue='City Library',
            maximum_capacity=5,
        )

    def test_admin_models_registered(self):
        self.assertIn(Event, admin.site._registry)
        self.assertIn(Registration, admin.site._registry)

    def test_event_list_and_detail_pages(self):
        list_resp = self.client.get(reverse('event-list'))
        self.assertEqual(list_resp.status_code, 200)
        self.assertContains(list_resp, 'Django Community Night')

        detail_resp = self.client.get(reverse('event-detail', args=[self.event.id]))
        self.assertEqual(detail_resp.status_code, 200)
        self.assertContains(detail_resp, '5 Seats Available')

    def test_web_registration_and_cancellation(self):
        post_resp = self.client.post(
            reverse('event-detail', args=[self.event.id]),
            {
                'participant_name': 'Jane Doe',
                'email': 'jane@example.com',
                'contact_number': '5551234567',
            },
        )
        self.assertEqual(post_resp.status_code, 302)
        self.assertEqual(self.event.available_seats, 4)

        reg = Registration.objects.get(email='jane@example.com')
        cancel_resp = self.client.post(reverse('registration-cancel', args=[reg.id]))
        self.assertEqual(cancel_resp.status_code, 302)
        reg.refresh_from_db()
        self.assertEqual(reg.status, Registration.Status.CANCELLED)
        self.assertEqual(self.event.available_seats, 5)
