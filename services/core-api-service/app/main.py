import json
import logging
import os
from contextlib import asynccontextmanager
from datetime import date
from uuid import uuid4

import httpx
import psycopg
from fastapi import BackgroundTasks, Depends, FastAPI, Header, HTTPException
from pydantic import BaseModel, Field, model_validator

from . import db, storage
from .schema import SCHEMA

logging.basicConfig(level=logging.INFO, format="%(levelname)s core-api-service %(message)s")
log = logging.getLogger("core-api")

AUTH_URL = os.getenv("AUTH_URL", "http://auth-service")
WORKER_URL = os.getenv("WORKER_URL", "http://worker-service")

pool = db.make_pool()


@asynccontextmanager
async def lifespan(_: FastAPI):
    pool.open(wait=True, timeout=60)
    db.migrate(pool, SCHEMA)
    yield
    pool.close()


app = FastAPI(title="core-api-service", lifespan=lifespan)


def current_user(authorization: str = Header(default="")) -> dict:
    try:
        resp = httpx.get(
            f"{AUTH_URL}/auth/verify", headers={"Authorization": authorization}, timeout=3
        )
    except httpx.HTTPError as exc:
        log.error("auth-service is not reachable: %s", exc)
        raise HTTPException(503, "authentication unavailable") from exc
    if resp.status_code != 200:
        raise HTTPException(401, "unauthorized")
    return resp.json()


class BookingIn(BaseModel):
    room_id: int
    check_in: date
    check_out: date

    @model_validator(mode="after")
    def check_dates(self):
        if self.check_out <= self.check_in:
            raise ValueError("check_out must be after check_in")
        return self


class ReviewIn(BaseModel):
    rating: int = Field(ge=1, le=5)
    text: str = Field(min_length=3, max_length=2000)


@app.get("/")
def index():
    return {"service": "hotel-booking", "version": os.getenv("APP_VERSION", "dev")}


@app.get("/health/live")
def live():
    return {"status": "ok"}


@app.get("/health/ready")
def ready():
    try:
        with pool.connection(timeout=2) as conn:
            conn.execute("SELECT 1")
    except Exception as exc:
        log.error("database is not reachable: %s", exc)
        raise HTTPException(503, "database unavailable") from exc
    return {"status": "ready"}


@app.get("/api/hotels")
def hotels():
    with pool.connection() as conn:
        return conn.execute("SELECT id, name, city, stars FROM hotels ORDER BY id").fetchall()


@app.get("/api/hotels/{hotel_id}/rooms")
def rooms(hotel_id: int):
    with pool.connection() as conn:
        return conn.execute(
            "SELECT id, number, kind, price_per_night FROM rooms "
            "WHERE hotel_id = %s ORDER BY number",
            (hotel_id,),
        ).fetchall()


def notify_worker(booking_id: int) -> None:
    # Best effort: if the call is lost, the worker's own sweep picks the booking up.
    try:
        httpx.post(
            f"{WORKER_URL}/jobs/bookings/{booking_id}",
            headers={"X-Internal-Token": os.environ["INTERNAL_TOKEN"]},
            timeout=5,
        ).raise_for_status()
    except httpx.HTTPError as exc:
        log.error("worker call failed for booking %s: %s", booking_id, exc)


@app.post("/api/bookings", status_code=201)
def create_booking(body: BookingIn, tasks: BackgroundTasks, user: dict = Depends(current_user)):
    try:
        with pool.connection() as conn:
            row = conn.execute(
                "INSERT INTO bookings (user_id, room_id, check_in, check_out) "
                "VALUES (%s, %s, %s, %s) RETURNING id, status",
                (user["user_id"], body.room_id, body.check_in, body.check_out),
            ).fetchone()
    except psycopg.errors.ExclusionViolation as exc:
        raise HTTPException(409, "room is already booked for these dates") from exc
    except psycopg.errors.ForeignKeyViolation as exc:
        raise HTTPException(404, "room not found") from exc
    tasks.add_task(notify_worker, row["id"])
    return row


@app.get("/api/bookings")
def my_bookings(user: dict = Depends(current_user)):
    with pool.connection() as conn:
        rows = conn.execute(
            "SELECT id, room_id, check_in, check_out, status, voucher_key FROM bookings "
            "WHERE user_id = %s ORDER BY id DESC",
            (user["user_id"],),
        ).fetchall()
    for row in rows:
        key = row.pop("voucher_key")
        row["voucher_url"] = (
            storage.presigned("get_object", os.environ["PROCESSED_BUCKET"], key) if key else None
        )
    return rows


@app.post("/api/hotels/{hotel_id}/reviews", status_code=201)
def create_review(hotel_id: int, body: ReviewIn, user: dict = Depends(current_user)):
    try:
        with pool.connection() as conn:
            row = conn.execute(
                "INSERT INTO reviews (hotel_id, user_id, rating, original_text) "
                "VALUES (%s, %s, %s, %s) RETURNING id",
                (hotel_id, user["user_id"], body.rating, body.text),
            ).fetchone()
    except psycopg.errors.ForeignKeyViolation as exc:
        raise HTTPException(404, "hotel not found") from exc
    # Uploading the file fires the Cloud Function that translates the review.
    try:
        storage.put_json(
            os.environ["RAW_BUCKET"],
            f"reviews/{row['id']}.json",
            json.dumps({"review_id": row["id"], "text": body.text}, ensure_ascii=False),
        )
    except Exception as exc:
        log.error("upload of review %s failed: %s", row["id"], exc)
        raise HTTPException(502, "review saved but not queued for translation") from exc
    return row


@app.get("/api/hotels/{hotel_id}/reviews")
def reviews(hotel_id: int):
    with pool.connection() as conn:
        return conn.execute(
            "SELECT id, rating, original_text, source_language, translated_text "
            "FROM reviews WHERE hotel_id = %s ORDER BY id DESC LIMIT 50",
            (hotel_id,),
        ).fetchall()


@app.post("/api/uploads")
def upload_url(user: dict = Depends(current_user)):
    """Private bucket: the client uploads and downloads only through short-lived presigned URLs."""
    key = f"tmp/{user['user_id']}/{uuid4().hex}"
    bucket = os.environ["RAW_BUCKET"]
    return {
        "key": key,
        "upload_url": storage.presigned("put_object", bucket, key),
        "expires_in": 600,
    }
