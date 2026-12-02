# SeatSure – Concurrency-Safe Seat Booking System

## Project Overview
SeatSure is a seat-booking backend application built using Python, FastAPI, and PostgreSQL.

It is designed to prevent overselling when multiple customers try to book the same seat simultaneously and to prevent duplicate bookings when requests are retried.

## Technologies Used
- Python
- FastAPI
- PostgreSQL
- SQLAlchemy
- Git and GitHub

## Key Features
- Create seat bookings through a REST API.
- Prevent two customers from booking the same seat.
- Use atomic database updates for seat reservation.
- Support idempotency keys to prevent duplicate bookings.
- Handle simultaneous booking requests.
- Store booking information in PostgreSQL.

## Project Structure
```text
SeatSure/
│
├── .gitignore
└── backend/
    ├── main.py
    ├── database.py
    └── concurrency_test.py
```

## Setup Instructions

1. Install Python and PostgreSQL.
2. Create a PostgreSQL database named `seatsure_db`.
3. Configure the database connection using environment variables in a `.env` file inside the backend folder.
4. Create and activate a Python virtual environment.
5. Install the required packages:
   - fastapi
   - uvicorn
   - sqlalchemy
   - psycopg
   - python-dotenv

## Run the Application

Open PowerShell inside the backend folder and activate the virtual environment.

Run:

```bash
uvicorn main:app --reload
```

Open the API documentation:

http://127.0.0.1:8000/docs

## Concurrency Testing

Run the simultaneous booking test:

```bash
python concurrency_test.py
```

The test sends 10 simultaneous booking requests for the same seat.

Expected result:
- 1 successful booking
- 9 conflict responses
- No overselling

## Project Status
Core booking API implemented and initial concurrency testing passed. Further retry-handling improvements and final verification are in progress.