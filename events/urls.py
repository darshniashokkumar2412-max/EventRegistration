from django.urls import path

from . import views

urlpatterns = [
    # REST API endpoints - Events
    path('api/events/', views.EventListCreateAPIView.as_view(), name='api-event-list-create'),
    path(
        'api/events/<int:pk>/',
        views.EventRetrieveUpdateDestroyAPIView.as_view(),
        name='api-event-detail',
    ),
    path(
        'api/events/<int:pk>/registrations/',
        views.EventRegistrationsListAPIView.as_view(),
        name='api-event-registrations',
    ),
    # REST API endpoints - Registrations
    path(
        'api/registrations/',
        views.RegistrationListCreateAPIView.as_view(),
        name='api-registration-list-create',
    ),
    path(
        'api/registrations/<int:pk>/',
        views.RegistrationRetrieveDestroyAPIView.as_view(),
        name='api-registration-detail',
    ),
    # Web UI routes
    path('', views.event_list_view, name='event-list'),
    path('events/create/', views.event_create_view, name='event-create'),
    path('events/<int:pk>/', views.event_detail_view, name='event-detail'),
    path('events/<int:pk>/edit/', views.event_update_view, name='event-update'),
    path('events/<int:pk>/delete/', views.event_delete_view, name='event-delete'),
    path('registrations/', views.registration_list_view, name='registration-list'),
    path(
        'registrations/<int:pk>/cancel/',
        views.cancel_registration_view,
        name='registration-cancel',
    ),
]
