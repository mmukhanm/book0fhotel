import logging
from contextlib import asynccontextmanager

import jwt
import psycopg
from fastapi import FastAPI, Header, HTTPException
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
"""

pool = db.make_pool()


@asynccontextmanager
async def lifespan(_: FastAPI):
    pool.open(wait=True, timeout=60)
    db.migrate(pool, SCHEMA)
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
            "SELECT id, email, password_hash FROM users WHERE email = %s", (body.email.lower(),)
        ).fetchone()
    if not user or not security.verify_password(body.password, user["password_hash"]):
        log.warning("failed login")
        raise HTTPException(401, "invalid email or password")
    return {"access_token": security.issue_token(user["id"], user["email"]), "token_type": "bearer"}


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
    return {"user_id": int(claims["sub"]), "email": claims["email"]}
