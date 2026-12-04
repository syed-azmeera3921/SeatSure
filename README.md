# SeatSure – Concurrency-Safe Seat Booking System

## Project Overview

SeatSure is a concurrency-safe seat booking backend developed using Python, FastAPI, and PostgreSQL.

The system is designed to prevent overselling when multiple users attempt to reserve the same seat and to prevent duplicate bookings when a request is retried.

## Technologies Used

- Python
- FastAPI
- PostgreSQL
- SQLAlchemy
- Psycopg
- PyJWT
- Git and GitHub

## Key Features

- REST API for event and seat management.
- User registration and login.
- JWT-based authentication.
- Temporary seat holds with expiration.
- Safe seat reservation using database transactions and row-level locking.
- Booking confirmation.
- Idempotency keys to prevent duplicate bookings on retries.
- Protection against simultaneous attempts to hold the same seat.
- Hold cancellation and seat release.
- Personal booking history.

## Project Structure

```text
SeatSure/
├── .gitignore
├── README.md
├── requirements.txt
└── backend/
    ├── main.py
    ├── database.py
    ├── schema.sql
    └── concurrency_test.py
```

## Prerequisites

- Python 3.10 or later
- PostgreSQL
- Git

## Setup Instructions

### 1. Clone the repository

```bash
git clone https://github.com/syed-azmeera3921/SeatSure.git
cd SeatSure
```

### 2. Create a PostgreSQL database

Create a database named:

```text
seatsure_db
```

Run the SQL commands from `backend/schema.sql` in the database if setting up a fresh database.

### 3. Configure environment variables

Create a `.env` file inside the `backend` folder.

Configure the database connection and JWT secret according to the settings expected by `database.py` and `main.py`.

Do not upload `.env` or expose passwords and secret keys.

### 4. Create a virtual environment

```bash
cd backend
python -m venv venv
```

Activate it in Windows PowerShell:

```powershell
.\venv\Scripts\Activate.ps1
```

### 5. Install dependencies

```bash
pip install -r ..\requirements.txt
```

## Run the Application

From the backend folder, execute:

```bash
python -m uvicorn main:app --reload
```

Open the API documentation:

http://127.0.0.1:8000/docs

## API Features

| Endpoint | Method | Purpose |
|---|---|---|
| `/health` | GET | Health check |
| `/db-check` | GET | Database connection check |
| `/signup` | POST | User registration |
| `/login` | POST | User authentication |
| `/me` | GET | Current user details |
| `/events` | GET | List events |
| `/events/{event_id}/seats` | GET | View seat availability |
| `/holds` | POST | Create a temporary seat hold |
| `/confirm-booking` | POST | Confirm a booking |
| `/holds/{hold_id}` | DELETE | Cancel a hold |
| `/my-bookings` | GET | View personal bookings |

## Testing and Verification

The following API behaviors have been manually verified through Swagger:

- Database connectivity.
- User authentication.
- Successful seat hold creation.
- Successful booking confirmation.
- Idempotent booking retry returning the original booking.
- Rejection of a second user's attempt to hold an already-held seat.
- Hold cancellation.
- Seat availability after cancellation.

The separate concurrency test script is included in the backend folder for additional testing.

## Project Status

The core SeatSure booking API has been implemented and its main booking, retry-protection, concurrent hold-protection, and cancellation flows have been tested.

Further validation and deployment are part of the project preparation process.