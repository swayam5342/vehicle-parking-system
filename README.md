<div align="center">

<img src="docs/icon.svg" width="88" height="88" alt="Vehicle Parking System API">

# Vehicle Parking System API

**Book a spot, pay by the hour.**

The backend of a vehicle parking system: a JSON API written in **Python** with **Flask**. Admins manage **parking lots**, users **reserve and release spots** and are charged by the hour, and **Celery** jobs email reminders, reports and CSV exports.

[![Python](https://img.shields.io/badge/Python-3.12%2B-4cb3f0?style=flat-square&logo=python&logoColor=white&labelColor=0d3a55)](pyproject.toml)
[![Flask](https://img.shields.io/badge/Flask-3.1-4cb3f0?style=flat-square&logo=flask&logoColor=white&labelColor=0d3a55)](requirements.txt)
[![Celery](https://img.shields.io/badge/Celery-5.5-4cb3f0?style=flat-square&logo=celery&logoColor=white&labelColor=0d3a55)](#background-jobs)
[![Redis](https://img.shields.io/badge/cache%20and%20queue-Redis-4cb3f0?style=flat-square&logo=redis&logoColor=white&labelColor=0d3a55)](#prerequisites)
[![SQLite](https://img.shields.io/badge/storage-SQLite-4cb3f0?style=flat-square&logo=sqlite&logoColor=white&labelColor=0d3a55)](#configuration)

[**Frontend**](https://github.com/swayam5342/vehicle-parking-system-frontend) &nbsp;&middot;&nbsp; [Running the API](#running-the-api) &nbsp;&middot;&nbsp; [API Reference](#api-reference) &nbsp;&middot;&nbsp; [Configuration](#configuration)

</div>

<br>

## Table of Contents

| | |
| :--- | :--- |
| **Overview** | [Features](#features) &middot; [Project Layout](#project-layout) |
| **Setup** | [Prerequisites](#prerequisites) &middot; [Running the API](#running-the-api) &middot; [Configuration](#configuration) |
| **API** | [API Reference](#api-reference) &middot; [Examples (CURL)](#examples-curl) |
| **Reference** | [Background Jobs](#background-jobs) &middot; [Known Limits](#known-limits) &middot; [Verification & Testing](#verification--testing) |

<br>

## Features

| Feature | What it means |
| :--- | :--- |
| **Lots and spots** | Creating a lot also creates its spots. A lot with an occupied spot cannot be deleted. |
| **Reservations** | A user picks a lot and gets its first free spot. |
| **Hourly pricing** | Cost is hours parked times the lot's price, with a minimum of 1 hour. |
| **Roles** | JWT login, valid for 24 hours. Admin routes check the user's role in the database. |
| **Caching** | The lots list is cached in Redis for 60 seconds and cleared when an admin changes a lot. |
| **Email jobs** | New-lot reminders, parking reports and CSV exports run in Celery. |

<br>

## Prerequisites

| Requirement | When |
| :--- | :--- |
| **Python 3.12+** | Always. |
| **Redis on port 6379** | Always: it holds the cache and the job queue. |
| **An SMTP account** | Only to send the emails. |

<br>

## Running the API

**1. Clone and install**

```bash
git clone https://github.com/swayam5342/vehicle-parking-system.git
cd vehicle-parking-system
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

**2. Create a `.env` file**

```env
SECRET_KEY=a-long-random-string
JWT_SECRET_KEY=another-long-random-string
MAIL_USERNAME=you@example.com
MAIL_PASSWORD=your-app-password
```

**3. Start it, with Redis running**

```bash
python main.py
```

The API listens on `http://127.0.0.1:5000`. The first start creates the database and an admin account: `admin@parking.com` with the password `admin123`.

> [!IMPORTANT]
> The admin password and the fallback secret keys are public in this repo. Change all three before anyone else can reach the API: with the default `JWT_SECRET_KEY`, anyone can forge an admin login.

> [!WARNING]
> `main.py` runs Flask's development server in debug mode. Do not expose it to the internet.

**4. Start the email jobs (optional)**

In two more terminals, with the virtual environment active:

```bash
celery -A main.celeary worker --loglevel=info
```

```bash
celery -A main.celeary beat --loglevel=info
```

> [!NOTE]
> `celeary` is spelled that way in [`main.py`](main.py). On Windows, add `--pool=solo` to the worker command.

<br>

## Configuration

Set these in the environment or in `.env`.

| Variable | Default | Purpose |
| :--- | :--- | :--- |
| `SECRET_KEY` | `secret-key` | Flask secret key. |
| `JWT_SECRET_KEY` | `jwt-secret-key` | Signs login tokens. |
| `DATABASE_URL` | `sqlite:///parking.db` | Database, stored in `instance/` by default. |
| `CELERY_BROKER_URL` | `redis://localhost:6379/1` | Job queue. |
| `CELERY_RESULT_BACKEND` | `redis://localhost:6379/1` | Job results. |
| `FRONTEND_URL` | `http://localhost:3000` | Base of the link in reminder emails. |
| `MAIL_SERVER` | `smtp.gmail.com` | SMTP server. |
| `MAIL_PORT` | `587` | SMTP port. |
| `MAIL_USE_TLS` | `True` | Use TLS for SMTP. |
| `MAIL_USERNAME` | none | SMTP login and sender address. |
| `MAIL_PASSWORD` | none | SMTP password. |
| `MAIL_NAME` | `Parking App` | Sender name. |

The cache always uses Redis at `127.0.0.1:6379`, database 0.

<br>

## API Reference

Send the login token as `Authorization: Bearer <token>`.

| Method | Route | Purpose | Auth |
| :--- | :--- | :--- | :--- |
| `POST` | `/api/register` | Create an account | None |
| `POST` | `/api/login` | Get a token | None |
| `POST` | `/api/logout` | Revoke the current token | User |
| `GET` | `/api/profile` | Your profile | User |
| `PUT` | `/api/profile` | Update your username, email, password or PIN code | User |
| `GET` | `/api/lots` | List lots and spots, filtered by `name`, `address` or `pincode` | User |
| `GET` | `/api/lots/<id>` | One lot | User |
| `POST` | `/api/lots` | Create a lot | Admin |
| `PUT` | `/api/lots/<id>` | Update a lot | Admin |
| `DELETE` | `/api/lots/<id>` | Delete a lot | Admin |
| `GET` | `/api/spots/<id>` | One spot | User |
| `DELETE` | `/api/spots/<id>` | Delete a spot | Admin |
| `POST` | `/api/reservations/` | Reserve a spot in a lot | User |
| `GET` | `/api/reservations/` | Your reservations, with an optional `limit` | User |
| `GET` | `/api/reservations/<id>` | One of your reservations | User |
| `GET` | `/api/reservations/active` | Your active reservation and its cost so far | User |
| `POST` | `/api/reservations/<id>/release` | Leave the spot and get the final cost | User |
| `GET` | `/api/reservations/history` | History, filtered by `start_date`, `end_date` or `lot_id` | User |
| `GET` | `/api/user/dashboard` | Active reservations and the 5 most recent | User |
| `GET` | `/api/user/statistics` | Totals, spending and visits per lot | User |
| `POST` | `/api/export` | Email yourself a CSV of your reservations | User |
| `GET` | `/api/admin/users` | List all users | Admin |

<details>
<summary><b>Error responses</b></summary>

Errors from the app use `error`:

```json
{ "error": "Admin access required" }
```

A missing token is answered by the JWT library, which uses `msg`:

```json
{ "msg": "Missing Authorization Header" }
```

</details>

<br>

## Examples (CURL)

<details open>
<summary><b>Log in</b></summary>

```bash
curl -X POST http://127.0.0.1:5000/api/login \
  -H "Content-Type: application/json" \
  -d '{"email":"admin@parking.com","password":"admin123"}'
```

Copy `access_token` from the response, then:

```bash
TOKEN=paste-the-token-here
```

</details>

<details>
<summary><b>Create a lot</b> (admin)</summary>

```bash
curl -X POST http://127.0.0.1:5000/api/lots \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"name":"City Centre","address":"1 Main Road","pincode":"560001","price":40,"number_of_spots":3}'
```

```json
{
  "lot": {
    "address": "1 Main Road",
    "available_spots": 3,
    "created_at": "2026-12-28T18:36:18.654783",
    "id": 5,
    "name": "City Centre",
    "number_of_spots": 3,
    "occupied_spots": 0,
    "pincode": "560001",
    "price": 40.0
  },
  "message": "Parking lot added successfully"
}
```

</details>

<details>
<summary><b>Reserve a spot</b></summary>

```bash
curl -X POST http://127.0.0.1:5000/api/reservations/ \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"lot_id":1,"vehicle_number":"KA-01-AB-1234"}'
```

```json
{
  "message": "Parking spot reserved successfully",
  "reservation": {
    "id": 1,
    "leaving_timestamp": null,
    "lot_name": "Central Mall",
    "lot_price": 40.0,
    "parking_cost": null,
    "parking_timestamp": "2026-12-28T18:36:18.904884",
    "spot_id": 6,
    "spot_number": "S6",
    "user_id": 6,
    "username": "nila",
    "vehicle_number": "KA-01-AB-1234"
  }
}
```

</details>

<details>
<summary><b>Release a spot</b></summary>

```bash
curl -X POST http://127.0.0.1:5000/api/reservations/1/release \
  -H "Authorization: Bearer $TOKEN"
```

The response has the finished reservation and its `cost`.

</details>

<br>

## Background Jobs

Times are in the `Asia/Kolkata` time zone.

| Job | When | What it does |
| :--- | :--- | :--- |
| `daily_reminder` | Every day at 12:00 | Emails users about lots added in the last 24 hours that share their PIN code. |
| `monthly_report` | Every day at 09:30 | Emails each user their reservations and cost for the month so far. |
| `export_reservations_csv` | On `POST /api/export` | Emails the user a CSV of their reservations. |

<br>

## Project Layout

| Path | Responsibility |
| :--- | :--- |
| `main.py` | Starts the app. |
| `app/__init__.py` | Creates the app, logging, the admin account and the job schedule. |
| `app/config.py` | Settings and their defaults. |
| `app/models/` | Users, lots, spots and reservations. |
| `app/routes/` | The API routes. |
| `app/middleware/` | The admin check. |
| `app/utils/` | Background jobs, email and validation. |
| `app/templates/` | Email templates. |

<br>

## Known Limits

This was a course project and is archived, so these are not being fixed.

| Limit | Detail |
| :--- | :--- |
| **Monthly report runs daily** | Its schedule sets only a time, not a day of the month. |
| **Logout is not permanent** | Revoked tokens are kept in memory, so a restart makes unexpired ones valid again. |
| **Password rules are partial** | Password strength is checked when a profile is updated, not at registration. |
| **Test scripts do not run** | `test.py` calls a missing function, and `test_mail.py` has an unclosed quote. |

<br>

## Verification & Testing

There are no working automated tests. To check that the API is up, call a protected route without a token:

```bash
curl http://127.0.0.1:5000/api/lots
# {"msg":"Missing Authorization Header"}
```
