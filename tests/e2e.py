"""End-to-end check. Local: python tests/e2e.py. Cloud: python tests/e2e.py https://<ALB IP>"""

import json
import os
import ssl
import sys
import time
import urllib.error
import urllib.request
import uuid
from datetime import date, timedelta

CLOUD = sys.argv[1].rstrip("/") if len(sys.argv) > 1 else None
# Locally the gateway plays the load balancer, so both APIs share one address.
AUTH = CORE = CLOUD or os.getenv("E2E_URL", "http://localhost:8000")
# The cloud stand uses a self-signed certificate.
CONTEXT = ssl._create_unverified_context() if CLOUD else None


def call(method, url, body=None, token=None):
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    data = json.dumps(body).encode() if body is not None else None
    request = urllib.request.Request(url, data=data, method=method, headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=15, context=CONTEXT) as response:
            return response.status, json.loads(response.read())
    except urllib.error.HTTPError as error:
        return error.code, None


def expect(label, condition):
    print(("PASS " if condition else "FAIL ") + label)
    if not condition:
        sys.exit(1)


credentials = {"email": f"e2e-{uuid.uuid4().hex[:8]}@example.com", "password": "test-password-123"}
expect("register", call("POST", f"{AUTH}/auth/register", credentials)[0] == 201)
status, login = call("POST", f"{AUTH}/auth/login", credentials)
expect("login", status == 200)
token = login["access_token"]

hotels = call("GET", f"{CORE}/api/hotels")[1]
expect("hotels are listed", len(hotels) >= 3)
rooms = call("GET", f"{CORE}/api/hotels/{hotels[0]['id']}/rooms")[1]
start = date.today() + timedelta(days=30 + uuid.uuid4().int % 3000)
booking = {
    "room_id": rooms[0]["id"],
    "check_in": str(start),
    "check_out": str(start + timedelta(days=2)),
}
expect("booking without token is rejected", call("POST", f"{CORE}/api/bookings", booking)[0] == 401)
status, created = call("POST", f"{CORE}/api/bookings", booking, token)
expect("booking created", status == 201)
expect("double booking rejected", call("POST", f"{CORE}/api/bookings", booking, token)[0] == 409)

for _ in range(20):
    mine = call("GET", f"{CORE}/api/bookings", token=token)[1]
    if mine[0]["status"] == "confirmed":
        break
    time.sleep(1)
expect("worker confirmed the booking", mine[0]["status"] == "confirmed")
expect("voucher has a presigned URL", "Signature" in mine[0]["voucher_url"])
expect("guest cannot open admin API", call("GET", f"{CORE}/api/admin/stats", token=token)[0] == 403)
cancel_url = f"{CORE}/api/bookings/{created['id']}"
expect("guest cancels own booking", call("DELETE", cancel_url, token=token)[0] == 200)

review_url = f"{CORE}/api/hotels/{hotels[0]['id']}/reviews"
status, review = call("POST", review_url, {"rating": 5, "text": "Great view, kind staff"}, token)
expect("review accepted and uploaded", status == 201)

if CLOUD:
    for _ in range(30):
        found = next(r for r in call("GET", review_url)[1] if r["id"] == review["id"])
        if found["translated_text"]:
            break
        time.sleep(2)
    expect("Cloud Function translated the review", bool(found["translated_text"]))

# Administrator. Locally the account comes from docker-compose.yml; for the cloud
# stand pass ADMIN_PASSWORD (it is stored in Lockbox).
admin_password = os.getenv("ADMIN_PASSWORD") or (None if CLOUD else "local-admin-password")
if admin_password:
    status, login = call(
        "POST", f"{AUTH}/auth/login", {"email": "admin@hotel.kz", "password": admin_password}
    )
    expect("administrator signs in", status == 200 and login["role"] == "admin")
    admin = login["access_token"]
    expect("admin sees statistics", call("GET", f"{CORE}/api/admin/stats", token=admin)[0] == 200)
    expect("admin sees users", call("GET", f"{AUTH}/auth/users", token=admin)[0] == 200)
    expect("admin sees charts", call("GET", f"{CORE}/api/admin/charts", token=admin)[0] == 200)
    name = f"Test Hotel {uuid.uuid4().hex[:6]}"
    status, added = call(
        "POST", f"{CORE}/api/admin/hotels", {"name": name, "city": "Taraz", "stars": 3}, admin
    )
    expect("admin adds a hotel", status == 201)
    room_data = {"number": "1", "kind": "standard", "price_per_night": 10000}
    status, room = call(
        "POST", f"{CORE}/api/admin/hotels/{added['id']}/rooms", room_data, admin
    )
    expect("admin adds a room", status == 201)
    edited = {"name": name, "city": "Taraz", "stars": 4, "amenities": ["wifi"]}
    expect(
        "admin edits the hotel",
        call("PUT", f"{CORE}/api/admin/hotels/{added['id']}", edited, admin)[0] == 200,
    )
    price_url = f"{CORE}/api/admin/rooms/{room['id']}"
    expect(
        "admin changes the price",
        call("PATCH", price_url, {"price_per_night": 12000}, admin)[0] == 200,
    )
    expect(
        "admin removes the hotel",
        call("DELETE", f"{CORE}/api/admin/hotels/{added['id']}", token=admin)[0] == 200,
    )
