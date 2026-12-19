# EventHub Backend — DTI412 Midterm Practical

Backend RESTful API service for the **EventHub** Tech Conference Management Platform, built with **Django 5.x** and **Django REST Framework (DRF)**.

- **Student:** Lwin Min (`240702404542`)
- **Course:** DTI412 Special Topic in Application Development (Backend with Django)

## Features

1. **Email-Based Custom Authentication:** Custom `User` model (`AbstractUser` without `username`, `USERNAME_FIELD = 'email'`) with `CustomUserManager` and token login endpoint (`/api/auth/login/`).
2. **Data Modeling:** `User`, `Category` (auto-generated unique `slug`), and `Event` with `ForeignKey` relations (`category`, `organizer`) and `ManyToManyField` (`attendees`).
3. **ORM Optimization & Complex Lookups (`EventQuerySet` / `EventManager`):**
   - **N+1 Query Fix:** `active_with_relations()` uses `select_related('category', 'organizer')` and `prefetch_related('attendees')` — verified at a constant **2 SQL queries** regardless of event count.
   - **`Q` Object Lookup:** `budget_or_webdev()` retrieves events where `price < $50.00` OR `category.slug == 'webdev'`.
   - **`F` Expression Lookup:** `overbooked()` filters events where `registered_attendees > max_capacity`.
4. **RESTful DRF API:** Full CRUD viewsets with filtering (`?category=`, `?max_price=`, `?search=`, `?overbooked=true`, `?include_inactive=true`), validation, and proper HTTP status codes (`200`, `201`, `204`, `400`, `404`).

## Local Setup

```powershell
python -m venv venv
.\venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_eventhub
python manage.py runserver
```

### Seeded Test Accounts
| Role | Email | Password |
|---|---|---|
| Admin / Superuser | `admin@eventhub.io` | `EventHubAdmin123!` |
| Organizer | `organizer@eventhub.io` | `Organizer123!` |
| Attendee | `alice@eventhub.io` | `Attendee123!` |
| Attendee | `bob@eventhub.io` | `Attendee123!` |

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/api/auth/login/` | Email & password login (returns auth token) |
| `GET`, `POST` | `/api/users/` | List users or register a new user |
| `GET`, `POST` | `/api/categories/` | List or create categories |
| `GET`, `PUT`, `PATCH`, `DELETE` | `/api/categories/{id}/` | Retrieve, update, or delete a category |
| `GET`, `POST` | `/api/events/` | List active events (N+1 optimized) or create event |
| `GET`, `PUT`, `PATCH`, `DELETE` | `/api/events/{id}/` | Retrieve, update, or delete an event |
| `GET` | `/api/events/budget-or-webdev/` | Active events with `price < $50.00` OR `category__slug='webdev'` (`Q`) |
| `GET` | `/api/events/overbooked/` | Active events with `registered_attendees > max_capacity` (`F`) |

## Running Tests & Postman

```powershell
python manage.py test -v 2
```

Import `EventHub_API_Tests.postman_collection.json` into Postman while `runserver` is running at `http://127.0.0.1:8000` to execute all 11 requests verifying `200`, `201`, `204`, `400`, and `404` responses.
