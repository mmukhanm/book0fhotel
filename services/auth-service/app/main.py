import logging
import os
from contextlib import asynccontextmanager

import jwt
import psycopg
from fastapi import Depends, FastAPI, Header, HTTPException
from pydantic import BaseModel, Field

from . import db, security

logging.basicConfig(level=logging.INFO, format="%(levelname)s auth-service %(message)s")
log = logging.getLogger("auth")

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id            BIGSERIAL PRIMARY KEY,
    email         TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    created_at    TIMESTAMPTZ NOT NULL DEFAULT now()
);
ALTER TABLE users ADD COLUMN IF NOT EXISTS role TEXT NOT NULL DEFAULT 'user';
"""

pool = db.make_pool()


def ensure_admin() -> None:
    """The administrator account comes from configuration, never from public registration."""
    email, password = os.getenv("ADMIN_EMAIL"), os.getenv("ADMIN_PASSWORD")
    if not email or not password:
        return
    with pool.connection() as conn:
        conn.execute(
            "INSERT INTO users (email, password_hash, role) VALUES (%s, %s, 'admin') "
            "ON CONFLICT (email) DO UPDATE SET password_hash = EXCLUDED.password_hash, "
            "role = 'admin'",
            (email.lower(), security.hash_password(password)),
        )


@asynccontextmanager
async def lifespan(_: FastAPI):
    pool.open(wait=True, timeout=60)
    db.migrate(pool, SCHEMA)
    ensure_admin()
    yield
    pool.close()


app = FastAPI(title="auth-service", lifespan=lifespan)


class Credentials(BaseModel):
    email: str = Field(pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$", max_length=200)
    password: str = Field(min_length=8, max_length=100)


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


@app.post("/auth/register", status_code=201)
def register(body: Credentials):
    try:
        with pool.connection() as conn:
            row = conn.execute(
                "INSERT INTO users (email, password_hash) VALUES (%s, %s) RETURNING id",
                (body.email.lower(), security.hash_password(body.password)),
            ).fetchone()
    except psycopg.errors.UniqueViolation as exc:
        raise HTTPException(409, "email already registered") from exc
    return {"id": row["id"]}


@app.post("/auth/login")
def login(body: Credentials):
    with pool.connection() as conn:
        user = conn.execute(
            "SELECT id, email, password_hash, role FROM users WHERE email = %s",
            (body.email.lower(),),
        ).fetchone()
    if not user or not security.verify_password(body.password, user["password_hash"]):
        log.warning("failed login")
        raise HTTPException(401, "invalid email or password")
    token = security.issue_token(user["id"], user["email"], user["role"])
    return {"access_token": token, "token_type": "bearer", "role": user["role"]}


@app.get("/auth/verify")
def verify(authorization: str = Header(default="")):
    """Used by core-api-service to validate a client's token (REST call inside the cluster)."""
    scheme, _, token = authorization.partition(" ")
    if scheme.lower() != "bearer" or not token:
        raise HTTPException(401, "missing token")
    try:
        claims = security.decode_token(token)
    except jwt.PyJWTError as exc:
        raise HTTPException(401, "invalid token") from exc
    return {
        "user_id": int(claims["sub"]),
        "email": claims["email"],
        "role": claims.get("role", "user"),
    }


@app.get("/auth/users")
def users(claims: dict = Depends(verify)):
    if claims["role"] != "admin":
        raise HTTPException(403, "administrators only")
    with pool.connection() as conn:
        return conn.execute(
            "SELECT id, email, role, created_at FROM users ORDER BY id DESC LIMIT 500"
        ).fetchall()
