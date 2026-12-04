
import os
from datetime import datetime, timedelta, timezone

import jwt
from pwdlib import PasswordHash
from fastapi import FastAPI, Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from sqlalchemy import text
from pydantic import BaseModel, EmailStr

from database import get_db

app = FastAPI(title="SeatSure API")

SECRET_KEY = os.getenv("JWT_SECRET_KEY")
ALGORITHM = os.getenv("JWT_ALGORITHM", "HS256")
ACCESS_TOKEN_EXPIRE_MINUTES = 60

if not SECRET_KEY:
    raise RuntimeError("JWT_SECRET_KEY is missing from .env")

password_hash = PasswordHash.recommended()
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="login")


# -------------------------
# REQUEST MODELS
# -------------------------

class SignupRequest(BaseModel):
    name: str
    email: EmailStr
    password: str


class HoldRequest(BaseModel):
    seat_id: int


class ConfirmRequest(BaseModel):
    hold_id: int
    idempotency_key: str


# -------------------------
# AUTHENTICATION
# -------------------------

def create_access_token(user_id: int):
    expire = datetime.now(timezone.utc) + timedelta(
        minutes=ACCESS_TOKEN_EXPIRE_MINUTES
    )

    return jwt.encode(
        {"sub": str(user_id), "exp": expire},
        SECRET_KEY,
        algorithm=ALGORITHM
    )


def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db)
):
    try:
        payload = jwt.decode(
            token,
            SECRET_KEY,
            algorithms=[ALGORITHM]
        )
        user_id = int(payload["sub"])
    except Exception:
        raise HTTPException(
            status_code=401,
            detail="Invalid or expired token"
        )

    user = db.execute(
        text("""
            SELECT id, name, email
            FROM users
            WHERE id = :user_id
        """),
        {"user_id": user_id}
    ).mappings().first()

    if not user:
        raise HTTPException(
            status_code=401,
            detail="User not found"
        )

    return dict(user)


# -------------------------
# HOME AND HEALTH
# -------------------------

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
    return {"message": "Database connected", "result": result}


# -------------------------
# SIGNUP
# -------------------------

@app.post("/signup")
def signup(
    request: SignupRequest,
    db: Session = Depends(get_db)
):
    existing = db.execute(
        text("SELECT id FROM users WHERE email = :email"),
        {"email": request.email}
    ).first()

    if existing:
        raise HTTPException(
            status_code=409,
            detail="Email already registered"
        )

    hashed_password = password_hash.hash(request.password)

    try:
        user = db.execute(
            text("""
                INSERT INTO users (name, email, password_hash)
                VALUES (:name, :email, :password_hash)
                RETURNING id, name, email
            """),
            {
                "name": request.name,
                "email": request.email,
                "password_hash": hashed_password
            }
        ).mappings().first()

        db.commit()
        return {"message": "Signup successful", "user": dict(user)}

    except Exception:
        db.rollback()
        raise HTTPException(status_code=409, detail="Signup failed")


# -------------------------
# LOGIN
# -------------------------

@app.post("/login")
def login(
    form: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db)
):
    user = db.execute(
        text("""
            SELECT id, name, email, password_hash
            FROM users
            WHERE email = :email
        """),
        {"email": form.username}
    ).mappings().first()

    if not user or not password_hash.verify(
        form.password, user["password_hash"]
    ):
        raise HTTPException(
            status_code=401,
            detail="Incorrect email or password"
        )

    token = create_access_token(user["id"])

    return {
        "access_token": token,
        "token_type": "bearer"
    }


# -------------------------
# CURRENT USER
# -------------------------

@app.get("/me")
def me(current_user: dict = Depends(get_current_user)):
    return current_user


# -------------------------
# EVENTS AND SEATS
# -------------------------

@app.get("/events")
def get_events(db: Session = Depends(get_db)):
    events = db.execute(
        text("""
            SELECT id, name, total_seats, created_at
            FROM events
            ORDER BY id
        """)
    ).mappings().all()

    return [dict(event) for event in events]


@app.get("/events/{event_id}/seats")
def get_event_seats(
    event_id: int,
    db: Session = Depends(get_db)
):
    seats = db.execute(
        text("""
            SELECT
                s.id,
                s.seat_number,
                CASE
                    WHEN EXISTS (
                        SELECT 1 FROM bookings b
                        WHERE b.seat_id = s.id
                    ) THEN 'booked'
                    WHEN EXISTS (
                        SELECT 1 FROM holds h
                        WHERE h.seat_id = s.id
                          AND h.status = 'active'
                          AND h.expires_at > NOW()
                    ) THEN 'held'
                    ELSE 'available'
                END AS status
            FROM seats s
            WHERE s.event_id = :event_id
            ORDER BY s.id
        """),
        {"event_id": event_id}
    ).mappings().all()

    return [dict(seat) for seat in seats]


# -------------------------
# CREATE TWO-MINUTE HOLD
# -------------------------

@app.post("/holds")
def create_hold(
    request: HoldRequest,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    try:
        seat = db.execute(
            text("""
                SELECT id, status
                FROM seats
                WHERE id = :seat_id
                FOR UPDATE
            """),
            {"seat_id": request.seat_id}
        ).mappings().first()

        if not seat:
            raise HTTPException(status_code=404, detail="Seat not found")

        db.execute(
            text("""
                UPDATE holds
                SET status = 'expired'
                WHERE seat_id = :seat_id
                  AND status = 'active'
                  AND expires_at <= NOW()
            """),
            {"seat_id": request.seat_id}
        )

        db.execute(
            text("""
                UPDATE seats
                SET status = 'available'
                WHERE id = :seat_id
                  AND status = 'held'
                  AND NOT EXISTS (
                      SELECT 1 FROM holds
                      WHERE seat_id = :seat_id
                        AND status = 'active'
                        AND expires_at > NOW()
                  )
                  AND NOT EXISTS (
                      SELECT 1 FROM bookings
                      WHERE seat_id = :seat_id
                  )
            """),
            {"seat_id": request.seat_id}
        )

        current_status = db.execute(
            text("""
                SELECT status FROM seats WHERE id = :seat_id
            """),
            {"seat_id": request.seat_id}
        ).scalar()

        if current_status != "available":
            raise HTTPException(
                status_code=409,
                detail="Seat is unavailable"
            )

        hold = db.execute(
            text("""
                INSERT INTO holds (
                    seat_id, user_id, status, expires_at
                )
                VALUES (
                    :seat_id, :user_id, 'active',
                    NOW() + INTERVAL '2 minutes'
                )
                RETURNING id, seat_id, user_id, status, expires_at
            """),
            {
                "seat_id": request.seat_id,
                "user_id": current_user["id"]
            }
        ).mappings().first()

        db.execute(
            text("""
                UPDATE seats
                SET status = 'held'
                WHERE id = :seat_id
            """),
            {"seat_id": request.seat_id}
        )

        db.commit()

        return {
            "message": "Seat held successfully",
            "hold": dict(hold)
        }

    except HTTPException:
        db.rollback()
        raise

    except Exception as exc:
        db.rollback()
        print("HOLD ERROR:", repr(exc))
        raise HTTPException(
            status_code=500,
            detail="Hold creation failed"
        )


# -------------------------
# CONFIRM HOLD AND BOOK SEAT
# -------------------------

@app.post("/confirm-booking")
def confirm_booking(
    request: ConfirmRequest,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    try:
        db.execute(
            text("""
                SELECT pg_advisory_xact_lock(
                    hashtextextended(:key, 0)
                )
            """),
            {"key": request.idempotency_key}
        )

        existing = db.execute(
            text("""
                SELECT id, seat_id, customer_name,
                       idempotency_key, booked_at, user_id
                FROM bookings
                WHERE idempotency_key = :key
            """),
            {"key": request.idempotency_key}
        ).mappings().first()

        if existing:
            if existing["user_id"] != current_user["id"]:
                raise HTTPException(
                    status_code=403,
                    detail="This booking belongs to another user"
                )

            db.commit()
            return {
                "message": "Booking already confirmed",
                "booking": dict(existing)
            }

        hold = db.execute(
            text("""
                SELECT id, seat_id, user_id, status, expires_at
                FROM holds
                WHERE id = :hold_id
                FOR UPDATE
            """),
            {"hold_id": request.hold_id}
        ).mappings().first()

        if not hold:
            raise HTTPException(status_code=404, detail="Hold not found")

        if hold["user_id"] != current_user["id"]:
            raise HTTPException(
                status_code=403,
                detail="This hold belongs to another user"
            )

        if hold["status"] != "active" or hold["expires_at"] <= datetime.now(timezone.utc):
            raise HTTPException(
                status_code=409,
                detail="Hold has expired or is not active"
            )

        seat = db.execute(
            text("""
                SELECT id, status
                FROM seats
                WHERE id = :seat_id
                FOR UPDATE
            """),
            {"seat_id": hold["seat_id"]}
        ).mappings().first()

        if not seat or seat["status"] != "held":
            raise HTTPException(
                status_code=409,
                detail="Seat is not held"
            )

        booking = db.execute(
            text("""
                INSERT INTO bookings (
                    seat_id, customer_name, idempotency_key,
                    booked_at, user_id
                )
                VALUES (
                    :seat_id, :customer_name, :key, NOW(), :user_id
                )
                RETURNING id, seat_id, customer_name,
                          idempotency_key, booked_at, user_id
            """),
            {
                "seat_id": hold["seat_id"],
                "customer_name": current_user["name"],
                "key": request.idempotency_key,
                "user_id": current_user["id"]
            }
        ).mappings().first()

        db.execute(
            text("""
                UPDATE holds
                SET status = 'confirmed'
                WHERE id = :hold_id
            """),
            {"hold_id": request.hold_id}
        )

        db.execute(
            text("""
                UPDATE seats
                SET status = 'booked'
                WHERE id = :seat_id
            """),
            {"seat_id": hold["seat_id"]}
        )

        db.commit()

        return {
            "message": "Booking confirmed successfully",
            "booking": dict(booking)
        }

    except HTTPException:
        db.rollback()
        raise

    except Exception as exc:
        db.rollback()
        print("CONFIRM ERROR:", repr(exc))
        raise HTTPException(
            status_code=409,
            detail="Booking confirmation failed"
        )


# -------------------------
# CANCEL ACTIVE HOLD
# -------------------------

@app.delete("/holds/{hold_id}")
def cancel_hold(
    hold_id: int,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    try:
        hold = db.execute(
            text("""
                SELECT id, seat_id, user_id, status
                FROM holds
                WHERE id = :hold_id
                FOR UPDATE
            """),
            {"hold_id": hold_id}
        ).mappings().first()

        if not hold:
            raise HTTPException(status_code=404, detail="Hold not found")

        if hold["user_id"] != current_user["id"]:
            raise HTTPException(
                status_code=403,
                detail="This hold belongs to another user"
            )

        if hold["status"] != "active":
            raise HTTPException(
                status_code=409,
                detail="Hold is not active"
            )

        db.execute(
            text("""
                UPDATE holds
                SET status = 'cancelled'
                WHERE id = :hold_id
            """),
            {"hold_id": hold_id}
        )

        db.execute(
            text("""
                UPDATE seats
                SET status = 'available'
                WHERE id = :seat_id
                  AND status = 'held'
                  AND NOT EXISTS (
                      SELECT 1 FROM holds
                      WHERE seat_id = :seat_id
                        AND status = 'active'
                        AND expires_at > NOW()
                  )
                  AND NOT EXISTS (
                      SELECT 1 FROM bookings
                      WHERE seat_id = :seat_id
                  )
            """),
            {"seat_id": hold["seat_id"]}
        )

        db.commit()
        return {"message": "Hold cancelled successfully"}

    except HTTPException:
        db.rollback()
        raise

    except Exception as exc:
        db.rollback()
        print("CANCEL ERROR:", repr(exc))
        raise HTTPException(
            status_code=500,
            detail="Hold cancellation failed"
        )


# -------------------------
# MY BOOKINGS
# -------------------------

@app.get("/my-bookings")
def my_bookings(
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    bookings = db.execute(
        text("""
            SELECT id, seat_id, customer_name,
                   idempotency_key, booked_at
            FROM bookings
            WHERE user_id = :user_id
            ORDER BY booked_at DESC
        """),
        {"user_id": current_user["id"]}
    ).mappings().all()

    return [dict(booking) for booking in bookings]
