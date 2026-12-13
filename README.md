# Event Registration System

A complete, database-backed **Event Registration System** built with **Python**, **Django**, **Django REST Framework (DRF)**, **SQLite**, and a clean **Bootstrap 5** web interface. Administrators can create and manage events via REST APIs, Django Admin, or the web interface, while participants can browse events, register for available seats, view their registrations, and cancel registrations.

---

## Features

### Event Management
- Create, view, update, and delete events via REST APIs, Django Admin, or the web interface.
- Tracks `event_name`, `description`, `event_date`, `event_time`, `venue`, `maximum_capacity`, and `created_at`.
- Automatically computes `registered_count`, `available_seats`, `is_full`, and `is_past`.
- Prevents reducing `maximum_capacity` below the number of already confirmed registrations.

### Participant Registration
- Register participants with `participant_name`, `email`, `contact_number`, and target `event`.
- Prevents duplicate confirmed registrations per event (case-insensitive email check + database partial `UniqueConstraint`).
- Prevents overbooking when an event reaches `maximum_capacity` (enforced atomically with `transaction.atomic()`).
- Rejects registrations for past events, invalid event IDs, missing fields, and invalid contact numbers.

### Registration Management
- List all registrations, filter by event (`?event=<id>`), email (`?email=<email>`), or status (`?status=confirmed|cancelled`).
- View all registrations for a specific event (`/api/events/<id>/registrations/`).
- View individual registration details.
- Cancel a registration (`DELETE /api/registrations/<id>/`), updating `status` to `cancelled` and immediately freeing up the seat.

### Django Admin & Web Interface
- Customized Django Admin panel with search, filters, inline registrations, seat counts, and bulk cancellation action.
- Clean Bootstrap 5 interface for browsing events, registering, managing events, and cancelling registrations.
- Included Postman collection at `postman/Event_Registration_System.postman_collection.json`.

---

## Technologies Used

- **Language:** Python 3.14
- **Backend Framework:** Django 6.1.4
- **API Framework:** Django REST Framework 3.18.3
- **Database:** SQLite3 (Django ORM)
- **Frontend UI:** HTML5, CSS3, Bootstrap 5.3
- **API Testing:** Postman / Django REST Framework `APITestCase`

---

## Database Design

The application uses two relational models in SQLite (`events/models.py`) with a **One-to-Many** relationship (`Event` -> `Registration`):

### `Event`
| Field | Type | Description / Constraints |
| --- | --- | --- |
| `id` | `BigAutoField` | Primary Key |
| `event_name` | `CharField(200)` | Name of the event |
| `description` | `TextField` | Event details |
| `event_date` | `DateField` | Scheduled date |
| `event_time` | `TimeField` | Scheduled time |
| `venue` | `CharField(255)` | Event location |
| `maximum_capacity` | `PositiveIntegerField` | Minimum value `1` (DB `CheckConstraint`) |
| `created_at` | `DateTimeField` | Auto-set on creation |

### `Registration`
| Field | Type | Description / Constraints |
| --- | --- | --- |
| `id` | `BigAutoField` | Primary Key |
| `participant_name` | `CharField(150)` | Participant full name |
| `email` | `EmailField(254)` | Normalized lowercase email |
| `contact_number` | `CharField(20)` | Validated 7–15 digits |
| `event` | `ForeignKey(Event)` | Cascading FK (`related_name="registrations"`) |
| `registered_at` | `DateTimeField` | Auto-set on creation |
| `status` | `CharField(20)` | `confirmed` (default) or `cancelled` |

**Database Constraint:** Partial `UniqueConstraint` on `(event, email)` where `status='confirmed'` prevents duplicate active registrations while allowing re-registration after cancellation.

---

## Project Structure

```text
EventRegistration/
├── config/
│   ├── __init__.py
│   ├── asgi.py
│   ├── settings.py
│   ├── urls.py
│   └── wsgi.py
├── events/
│   ├── migrations/
│   │   ├── __init__.py
│   │   └── 0001_initial.py
│   ├── templates/events/
│   │   ├── base.html
│   │   ├── event_detail.html
│   │   ├── event_form.html
│   │   ├── event_list.html
│   │   └── registration_list.html
│   ├── __init__.py
│   ├── admin.py
│   ├── apps.py
│   ├── forms.py
│   ├── models.py
│   ├── serializers.py
│   ├── tests.py
│   ├── urls.py
│   └── views.py
├── postman/
│   └── Event_Registration_System.postman_collection.json
├── .gitignore
├── manage.py
├── README.md
└── requirements.txt
```

---

## Installation Instructions

1. **Clone the repository and navigate to the project root:**
   ```bash
   cd EventRegistration
   ```

2. **Create and activate a virtual environment:**
   ```bash
   python3 -m venv venv
   source venv/bin/activate   # On Windows: venv\Scripts\activate
   ```

3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Apply database migrations:**
   ```bash
   python manage.py migrate
   ```

5. **(Optional) Create an admin superuser for `/admin/`:**
   ```bash
   python manage.py createsuperuser
   ```

---

## How to Run the Project

Start the Django development server:

```bash
python manage.py runserver
```

Once running, access:
- **Web Interface:** http://127.0.0.1:8000/
- **Events REST API:** http://127.0.0.1:8000/api/events/
- **Registrations REST API:** http://127.0.0.1:8000/api/registrations/
- **Django Admin Panel:** http://127.0.0.1:8000/admin/

You can also import `postman/Event_Registration_System.postman_collection.json` into Postman to test all endpoints directly.

---

## API Endpoint Documentation

### Event Endpoints
| Method | Endpoint | Description | Success Status |
| --- | --- | --- | --- |
| `GET` | `/api/events/` | List all events (supports `?search=` and `?upcoming=true`) | `200 OK` |
| `POST` | `/api/events/` | Create a new event | `201 Created` |
| `GET` | `/api/events/<id>/` | Retrieve event details and seat availability | `200 OK` |
| `PUT` | `/api/events/<id>/` | Full update of an event | `200 OK` |
| `PATCH` | `/api/events/<id>/` | Partial update of an event | `200 OK` |
| `DELETE` | `/api/events/<id>/` | Delete an event | `200 OK` |
| `GET` | `/api/events/<id>/registrations/` | List registrations for a specific event | `200 OK` |

### Registration Endpoints
| Method | Endpoint | Description | Success Status |
| --- | --- | --- | --- |
| `GET` | `/api/registrations/` | List all registrations (supports `?event=`, `?email=`, `?status=`) | `200 OK` |
| `POST` | `/api/registrations/` | Register a participant for an event | `201 Created` |
| `GET` | `/api/registrations/<id>/` | Retrieve individual registration details | `200 OK` |
| `DELETE` | `/api/registrations/<id>/` | Cancel a registration and restore seat availability | `200 OK` |

---

## Example API Requests and Responses

### 1. Create an Event (`POST /api/events/`)
**Request:**
```json
{
  "event_name": "Django Backend Summit",
  "description": "Hands-on workshop on building REST APIs with DRF.",
  "event_date": "2027-01-20",
  "event_time": "10:00:00",
  "venue": "Innovation Auditorium",
  "maximum_capacity": 50
}
```

**Response (`201 Created`):**
```json
{
  "id": 1,
  "event_name": "Django Backend Summit",
  "description": "Hands-on workshop on building REST APIs with DRF.",
  "event_date": "2027-01-20",
  "event_time": "10:00:00",
  "venue": "Innovation Auditorium",
  "maximum_capacity": 50,
  "registered_count": 0,
  "available_seats": 50,
  "is_full": false,
  "is_past": false,
  "created_at": "2026-12-13T06:45:00Z"
}
```

### 2. Register a Participant (`POST /api/registrations/`)
**Request:**
```json
{
  "participant_name": "Alice Johnson",
  "email": "alice@example.com",
  "contact_number": "+1 555-234-5678",
  "event": 1
}
```

**Response (`201 Created`):**
```json
{
  "id": 1,
  "participant_name": "Alice Johnson",
  "email": "alice@example.com",
  "contact_number": "+1 555-234-5678",
  "event": 1,
  "event_name": "Django Backend Summit",
  "registered_at": "2026-12-13T06:46:10Z",
  "status": "confirmed"
}
```

### 3. Duplicate Registration Error (`POST /api/registrations/`)
**Response (`400 Bad Request`):**
```json
{
  "email": [
    "This email is already registered for this event."
  ]
}
```

### 4. Event Capacity Full Error (`POST /api/registrations/`)
**Response (`400 Bad Request`):**
```json
{
  "event": [
    "This event has reached its maximum capacity."
  ]
}
```

### 5. Cancel a Registration (`DELETE /api/registrations/1/`)
**Response (`200 OK`):**
```json
{
  "message": "Registration cancelled successfully.",
  "registration": {
    "id": 1,
    "participant_name": "Alice Johnson",
    "email": "alice@example.com",
    "contact_number": "+1 555-234-5678",
    "event": 1,
    "event_name": "Django Backend Summit",
    "registered_at": "2026-12-13T06:46:10Z",
    "status": "cancelled"
  },
  "available_seats": 50
}
```

---

## Testing Instructions

Run the automated test suite:

```bash
python manage.py test -v 2
```

The test suite verifies:
- Event creation, listing, detail retrieval, updating, capacity reduction guard, and deletion
- Registration creation and automatic seat count updates
- Duplicate registration prevention (case-insensitive)
- Overbooking / maximum capacity validation
- Past event registration rejection
- Invalid event ID, missing fields, and invalid contact number handling
- Registration filtering and cancellation with seat restoration
- Web UI endpoints and Django Admin registration
