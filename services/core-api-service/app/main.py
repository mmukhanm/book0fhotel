import json
import logging
import os
from contextlib import asynccontextmanager
from datetime import date
from pathlib import Path
from uuid import uuid4

import httpx
import psycopg
from fastapi import BackgroundTasks, Depends, FastAPI, Header, HTTPException, Request
from fastapi.staticfiles import StaticFiles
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


def admin_user(user: dict = Depends(current_user)) -> dict:
    if user.get("role") != "admin":
        raise HTTPException(403, "administrators only")
    return user


class BookingIn(BaseModel):
    room_id: int
    check_in: date
    check_out: date

    @model_validator(mode="after")
    def check_dates(self):
        if self.check_out <= self.check_in:
            raise ValueError("check_out must be after check_in")
        if self.check_in < date.today():
            raise ValueError("check_in is in the past")
        return self


class ReviewIn(BaseModel):
    rating: int = Field(ge=1, le=5)
    text: str = Field(min_length=3, max_length=2000)


class HotelIn(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    city: str = Field(min_length=2, max_length=60)
    stars: int = Field(ge=1, le=5)
    description: str = Field(default="", max_length=1000)
    address: str = Field(default="", max_length=200)
    amenities: list[str] = Field(default_factory=list, max_length=12)
    image_url: str = Field(default="", max_length=500, pattern=r"^(https://\S+)?$")

    def values(self) -> tuple:
        return (self.name, self.city, self.stars, self.description, self.address,
                self.amenities, self.image_url)


class RoomIn(BaseModel):
    number: str = Field(min_length=1, max_length=10)
    kind: str = Field(pattern="^(standard|deluxe|suite)$")
    price_per_night: int = Field(gt=0, le=10_000_000)


class PriceIn(BaseModel):
    price_per_night: int = Field(gt=0, le=10_000_000)


@app.get("/api/version")
def version():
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


HOTEL_SELECT = """
SELECT h.id, h.name, h.city, h.stars, h.description, h.address, h.amenities, h.image_url,
       (SELECT min(price_per_night) FROM rooms r WHERE r.hotel_id = h.id) AS price_from,
       (SELECT round(avg(rating), 1)::float FROM reviews v WHERE v.hotel_id = h.id) AS rating,
       (SELECT count(*) FROM reviews v WHERE v.hotel_id = h.id) AS reviews_count
FROM hotels h
"""


@app.get("/api/hotels")
def hotels(check_in: date | None = None, check_out: date | None = None):
    with pool.connection() as conn:
        rows = conn.execute(HOTEL_SELECT + " ORDER BY h.stars DESC, h.id").fetchall()
        if check_in and check_out and check_out > check_in:
            free = {
                r["hotel_id"]: r["free"]
                for r in conn.execute(
                    "SELECT r.hotel_id, count(*) AS free FROM rooms r WHERE NOT EXISTS ("
                    "  SELECT 1 FROM bookings b WHERE b.room_id = r.id "
                    "  AND b.status <> 'cancelled' "
                    "  AND daterange(b.check_in, b.check_out) && daterange(%s, %s)"
                    ") GROUP BY r.hotel_id",
                    (check_in, check_out),
                ).fetchall()
            }
            for row in rows:
                row["free_rooms"] = free.get(row["id"], 0)
    return rows


@app.get("/api/hotels/{hotel_id}")
def hotel(hotel_id: int):
    with pool.connection() as conn:
        row = conn.execute(HOTEL_SELECT + " WHERE h.id = %s", (hotel_id,)).fetchone()
    if not row:
        raise HTTPException(404, "hotel not found")
    return row


@app.get("/api/reviews/latest")
def latest_reviews():
    """Best recent reviews for the home page."""
    with pool.connection() as conn:
        return conn.execute(
            "SELECT v.id, v.rating, coalesce(v.translated_text, v.original_text) AS text, "
            "h.id AS hotel_id, h.name AS hotel, h.city "
            "FROM reviews v JOIN hotels h ON h.id = v.hotel_id "
            "WHERE v.rating >= 4 ORDER BY v.id DESC LIMIT 3"
        ).fetchall()


@app.get("/api/hotels/{hotel_id}/rooms")
def rooms(hotel_id: int, check_in: date | None = None, check_out: date | None = None):
    with pool.connection() as conn:
        rows = conn.execute(
            "SELECT id, number, kind, price_per_night FROM rooms "
            "WHERE hotel_id = %s ORDER BY number",
            (hotel_id,),
        ).fetchall()
        if check_in and check_out and check_out > check_in:
            busy = {
                r["room_id"]
                for r in conn.execute(
                    "SELECT room_id FROM bookings WHERE status <> 'cancelled' "
                    "AND daterange(check_in, check_out) && daterange(%s, %s)",
                    (check_in, check_out),
                ).fetchall()
            }
            for row in rows:
                row["available"] = row["id"] not in busy
    return rows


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


BOOKING_SELECT = """
SELECT b.id, b.user_id, b.room_id, b.check_in, b.check_out, b.status, b.voucher_key,
       r.number AS room_number, r.kind AS room_kind, h.id AS hotel_id, h.name AS hotel,
       (b.check_out - b.check_in) * r.price_per_night AS total
FROM bookings b JOIN rooms r ON r.id = b.room_id JOIN hotels h ON h.id = r.hotel_id
"""


@app.get("/api/bookings")
def my_bookings(user: dict = Depends(current_user)):
    with pool.connection() as conn:
        rows = conn.execute(
            BOOKING_SELECT + " WHERE b.user_id = %s ORDER BY b.id DESC", (user["user_id"],)
        ).fetchall()
    for row in rows:
        key = row.pop("voucher_key")
        row["voucher_url"] = (
            storage.presigned("get_object", os.environ["PROCESSED_BUCKET"], key) if key else None
        )
    return rows


@app.delete("/api/bookings/{booking_id}")
def cancel_booking(booking_id: int, user: dict = Depends(current_user)):
    """Guests cancel their own bookings, an administrator can cancel any."""
    with pool.connection() as conn:
        row = conn.execute(
            "UPDATE bookings SET status = 'cancelled' "
            "WHERE id = %s AND status <> 'cancelled' AND (user_id = %s OR %s) RETURNING id, status",
            (booking_id, user["user_id"], user.get("role") == "admin"),
        ).fetchone()
    if not row:
        raise HTTPException(404, "booking not found")
    return row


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


# ---------- administration ----------
@app.get("/api/admin/stats")
def stats(_: dict = Depends(admin_user)):
    with pool.connection() as conn:
        return conn.execute(
            """
            SELECT (SELECT count(*) FROM hotels) AS hotels,
                   (SELECT count(*) FROM rooms) AS rooms,
                   (SELECT count(*) FROM bookings WHERE status = 'pending') AS pending,
                   (SELECT count(*) FROM bookings WHERE status = 'confirmed') AS confirmed,
                   (SELECT count(*) FROM bookings WHERE status = 'cancelled') AS cancelled,
                   (SELECT coalesce(sum((b.check_out - b.check_in) * r.price_per_night), 0)
                    FROM bookings b JOIN rooms r ON r.id = b.room_id
                    WHERE b.status = 'confirmed') AS revenue,
                   (SELECT count(*) FROM reviews) AS reviews,
                   (SELECT count(*) FROM reviews WHERE translated_text IS NULL) AS untranslated,
                   (SELECT round(avg(rating), 1)::float FROM reviews) AS rating
            """
        ).fetchone()


@app.get("/api/admin/charts")
def charts(_: dict = Depends(admin_user)):
    with pool.connection() as conn:
        daily = conn.execute(
            "SELECT d::date AS day, count(b.id) AS bookings "
            "FROM generate_series(current_date - 13, current_date, interval '1 day') d "
            "LEFT JOIN bookings b ON b.created_at::date = d::date "
            "GROUP BY d ORDER BY d"
        ).fetchall()
        by_hotel = conn.execute(
            "SELECT h.name AS hotel, "
            "coalesce(sum((b.check_out - b.check_in) * r.price_per_night), 0) AS revenue "
            "FROM hotels h LEFT JOIN rooms r ON r.hotel_id = h.id "
            "LEFT JOIN bookings b ON b.room_id = r.id AND b.status = 'confirmed' "
            "GROUP BY h.id, h.name ORDER BY revenue DESC, h.name LIMIT 8"
        ).fetchall()
    return {"daily": daily, "by_hotel": by_hotel}


@app.get("/api/admin/bookings")
def all_bookings(_: dict = Depends(admin_user)):
    with pool.connection() as conn:
        rows = conn.execute(BOOKING_SELECT + " ORDER BY b.id DESC LIMIT 500").fetchall()
    for row in rows:
        row.pop("voucher_key")
    return rows


@app.post("/api/admin/hotels", status_code=201)
def add_hotel(body: HotelIn, _: dict = Depends(admin_user)):
    try:
        with pool.connection() as conn:
            return conn.execute(
                "INSERT INTO hotels (name, city, stars, description, address, amenities, "
                "image_url) VALUES (%s, %s, %s, %s, %s, %s, %s) RETURNING id",
                body.values(),
            ).fetchone()
    except psycopg.errors.UniqueViolation as exc:
        raise HTTPException(409, "hotel with this name already exists") from exc


@app.put("/api/admin/hotels/{hotel_id}")
def edit_hotel(hotel_id: int, body: HotelIn, _: dict = Depends(admin_user)):
    try:
        with pool.connection() as conn:
            row = conn.execute(
                "UPDATE hotels SET name = %s, city = %s, stars = %s, description = %s, "
                "address = %s, amenities = %s, image_url = %s WHERE id = %s RETURNING id",
                (*body.values(), hotel_id),
            ).fetchone()
    except psycopg.errors.UniqueViolation as exc:
        raise HTTPException(409, "hotel with this name already exists") from exc
    if not row:
        raise HTTPException(404, "hotel not found")
    return row


def delete_row(table: str, row_id: int) -> dict:
    # `table` is a constant from this module, never user input.
    try:
        with pool.connection() as conn:
            row = conn.execute(f"DELETE FROM {table} WHERE id = %s RETURNING id", (row_id,))
            found = row.fetchone()
    except psycopg.errors.ForeignKeyViolation as exc:
        raise HTTPException(409, "there are bookings for it") from exc
    if not found:
        raise HTTPException(404, "not found")
    return found


@app.delete("/api/admin/hotels/{hotel_id}")
def remove_hotel(hotel_id: int, _: dict = Depends(admin_user)):
    return delete_row("hotels", hotel_id)


@app.post("/api/admin/hotels/{hotel_id}/rooms", status_code=201)
def add_room(hotel_id: int, body: RoomIn, _: dict = Depends(admin_user)):
    try:
        with pool.connection() as conn:
            return conn.execute(
                "INSERT INTO rooms (hotel_id, number, kind, price_per_night) "
                "VALUES (%s, %s, %s, %s) RETURNING id",
                (hotel_id, body.number, body.kind, body.price_per_night),
            ).fetchone()
    except psycopg.errors.UniqueViolation as exc:
        raise HTTPException(409, "room number already exists") from exc
    except psycopg.errors.ForeignKeyViolation as exc:
        raise HTTPException(404, "hotel not found") from exc


@app.patch("/api/admin/rooms/{room_id}")
def change_price(room_id: int, body: PriceIn, _: dict = Depends(admin_user)):
    with pool.connection() as conn:
        row = conn.execute(
            "UPDATE rooms SET price_per_night = %s WHERE id = %s RETURNING id",
            (body.price_per_night, room_id),
        ).fetchone()
    if not row:
        raise HTTPException(404, "room not found")
    return row


@app.delete("/api/admin/rooms/{room_id}")
def remove_room(room_id: int, _: dict = Depends(admin_user)):
    return delete_row("rooms", room_id)


@app.get("/api/admin/reviews")
def all_reviews(_: dict = Depends(admin_user)):
    with pool.connection() as conn:
        return conn.execute(
            "SELECT v.id, v.rating, v.original_text, v.translated_text, v.source_language, "
            "v.created_at, h.name AS hotel FROM reviews v JOIN hotels h ON h.id = v.hotel_id "
            "ORDER BY v.id DESC LIMIT 500"
        ).fetchall()


@app.delete("/api/admin/reviews/{review_id}")
def remove_review(review_id: int, _: dict = Depends(admin_user)):
    return delete_row("reviews", review_id)


@app.middleware("http")
async def revalidate_site(request: Request, call_next):
    """Browsers must re-check the site's files, so an update is visible right after a rollout."""
    response = await call_next(request)
    if not request.url.path.startswith(("/api/", "/health/")):
        response.headers["Cache-Control"] = "no-cache"
    return response


# The website. Mounted last so that API routes take precedence.
app.mount("/", StaticFiles(directory=Path(__file__).parent / "static", html=True), name="site")
