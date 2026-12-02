
from fastapi import FastAPI, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import text
from pydantic import BaseModel
from datetime import datetime, timezone

from database import get_db

app = FastAPI(title="SeatSure API")


class BookingRequest(BaseModel):
    seat_id: str
    customer_name: str
    idempotency_key: str


@app.get("/")
def home():
    return {
        "message": "Welcome to SeatSure!",
        "status": "Backend is running successfully"
    }


@app.get("/health")
def health_check():
    return {"status": "healthy"}


@app.get("/db-check")
def database_check(db: Session = Depends(get_db)):
    result = db.execute(text("SELECT 1")).scalar()

    return {
        "message": "Database connected to FastAPI successfully!",
        "result": result
    }


@app.post("/bookings")
def create_booking(
    request: BookingRequest,
    db: Session = Depends(get_db)
):
    try:
        # 1. Lock requests using the same idempotency key
        db.execute(
            text("""
                SELECT pg_advisory_xact_lock(
                    hashtextextended(:key, 0)
                )
            """),
            {"key": request.idempotency_key}
        )

        # 2. Check whether this request was already processed
        existing = db.execute(
            text("""
                SELECT id, seat_id, customer_name,
                       idempotency_key, booked_at
                FROM bookings
                WHERE idempotency_key = :key
            """),
            {"key": request.idempotency_key}
        ).mappings().first()

        if existing:
            db.commit()
            return {
                "message": "Booking already exists",
                "booking": dict(existing)
            }

        # 3. Atomically reserve the seat
        seat = db.execute(
            text("""
                UPDATE seats
                SET status = 'booked'
                WHERE id = :seat_id
                  AND status = 'available'
                RETURNING id
            """),
            {"seat_id": request.seat_id}
        ).first()

        if not seat:
            db.rollback()
            raise HTTPException(
                status_code=409,
                detail="Seat is unavailable or does not exist"
            )

        # 4. Insert the booking
        booking = db.execute(
            text("""
                INSERT INTO bookings
                (seat_id, customer_name, idempotency_key, booked_at)
                VALUES
                (:seat_id, :customer_name, :key, :booked_at)
                RETURNING id
            """),
            {
                "seat_id": request.seat_id,
                "customer_name": request.customer_name,
                "key": request.idempotency_key,
                "booked_at": datetime.now(timezone.utc)
            }
        ).first()

        booking_id = booking[0]

        # 5. Commit the seat and booking together
        db.commit()

        return {
            "message": "Seat booked successfully!",
            "booking_id": booking_id,
            "seat_id": request.seat_id,
            "customer_name": request.customer_name
        }

    except HTTPException:
        db.rollback()
        raise

    except Exception as exc:
        db.rollback()
        print("BOOKING ERROR:", repr(exc))
        raise HTTPException(
            status_code=409,
            detail="Booking failed. Check the server terminal."
        )
