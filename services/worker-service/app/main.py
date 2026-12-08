import asyncio
import hmac
import logging
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI, Header, HTTPException

from . import db, storage

logging.basicConfig(level=logging.INFO, format="%(levelname)s worker-service %(message)s")
log = logging.getLogger("worker")

SWEEP_SECONDS = int(os.getenv("SWEEP_SECONDS", "30"))

pool = db.make_pool()


def voucher_text(booking: dict) -> str:
    nights = (booking["check_out"] - booking["check_in"]).days
    return (
        f"Booking voucher #{booking['id']}\n"
        f"Hotel: {booking['hotel']}\n"
        f"Room: {booking['number']}\n"
        f"Dates: {booking['check_in']} - {booking['check_out']} ({nights} nights)\n"
        f"Total: {nights * booking['price_per_night']} KZT\n"
    )


def process(booking_id: int) -> bool:
    """Confirm one pending booking. Safe to repeat: state changes only after the upload."""
    with pool.connection() as conn, conn.transaction():
        booking = conn.execute(
            "SELECT b.id, b.check_in, b.check_out, r.number, r.price_per_night, h.name AS hotel "
            "FROM bookings b JOIN rooms r ON r.id = b.room_id JOIN hotels h ON h.id = r.hotel_id "
            "WHERE b.id = %s AND b.status = 'pending' FOR UPDATE OF b SKIP LOCKED",
            (booking_id,),
        ).fetchone()
        if not booking:
            return False
        key = f"vouchers/{booking_id}.txt"
        storage.put_text(os.environ["PROCESSED_BUCKET"], key, voucher_text(booking))
        conn.execute(
            "UPDATE bookings SET status = 'confirmed', voucher_key = %s WHERE id = %s",
            (key, booking_id),
        )
    log.info("booking %s confirmed", booking_id)
    return True


def sweep() -> None:
    with pool.connection() as conn:
        ids = [
            row["id"]
            for row in conn.execute(
                "SELECT id FROM bookings WHERE status = 'pending' ORDER BY id LIMIT 100"
            ).fetchall()
        ]
    for booking_id in ids:
        process(booking_id)


async def sweep_forever():
    while True:
        try:
            await asyncio.to_thread(sweep)
        except Exception as exc:
            log.error("sweep failed: %s", exc)
        await asyncio.sleep(SWEEP_SECONDS)


@asynccontextmanager
async def lifespan(_: FastAPI):
    pool.open(wait=True, timeout=60)
    task = asyncio.create_task(sweep_forever())
    yield
    task.cancel()
    pool.close()


app = FastAPI(title="worker-service", lifespan=lifespan)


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


@app.post("/jobs/bookings/{booking_id}")
def job(booking_id: int, x_internal_token: str = Header(default="")):
    if not hmac.compare_digest(x_internal_token, os.environ["INTERNAL_TOKEN"]):
        raise HTTPException(401, "unauthorized")
    return {"processed": process(booking_id)}
