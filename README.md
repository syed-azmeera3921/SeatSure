# SeatSure – Concurrency-Safe Seat Booking System

## Project Overview
SeatSure is a concurrency-safe seat booking backend built using Python, FastAPI, and PostgreSQL.

It prevents overselling when multiple customers try to book the same seat simultaneously and prevents duplicate bookings when requests are retried.

## Technologies Used
- Python
- FastAPI
- PostgreSQL
- SQLAlchemy
- Git and GitHub

## Key Features
- REST API for seat booking.
- Prevents multiple customers from booking the same seat.
- Uses atomic database updates to reserve seats safely.
- Uses idempotency keys to prevent duplicate bookings on retries.
- Handles simultaneous booking requests.
- Stores booking information in PostgreSQL.

## Project Structure
```text
SeatSure/
├── .gitignore
├── README.md
└── backend/
    ├── main.py
    ├── database.py
    ├── concurrency_test.py
    └── schema.sql
```

## Setup Instructions
1. Install Python and PostgreSQL.
2. Create a PostgreSQL database named `seatsure_db`.
3. Configure database environment variables in a `.env` file inside the backend folder.
4. Create and activate a Python virtual environment.
5. Install the required packages:

```bash
pip install fastapi uvicorn sqlalchemy psycopg python-dotenv
```

## Run the Application

Open PowerShell inside the backend folder, activate the virtual environment, and run:

```bash
uvicorn main:app --reload
```

Open API documentation:

`http://127.0.0.1:8000/docs`

## Concurrency Testing

Run:

```bash
python concurrency_test.py
```

The test sends 10 simultaneous booking requests for each of three seats.

Expected result for each seat:
- 1 successful booking.
- 9 conflict responses.
- No overselling.

## Project Status

Core booking API implemented successfully. Concurrent booking tests passed for three seats, with one successful booking and nine conflict responses per seat. The project uses atomic seat updates, database constraints, and idempotency keys to protect booking operations.