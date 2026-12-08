SCHEMA = """
CREATE EXTENSION IF NOT EXISTS btree_gist;

CREATE TABLE IF NOT EXISTS hotels (
    id    SERIAL PRIMARY KEY,
    name  TEXT NOT NULL UNIQUE,
    city  TEXT NOT NULL,
    stars SMALLINT NOT NULL CHECK (stars BETWEEN 1 AND 5)
);

CREATE TABLE IF NOT EXISTS rooms (
    id              SERIAL PRIMARY KEY,
    hotel_id        INT NOT NULL REFERENCES hotels(id) ON DELETE CASCADE,
    number          TEXT NOT NULL,
    kind            TEXT NOT NULL,
    price_per_night INT NOT NULL CHECK (price_per_night > 0),
    UNIQUE (hotel_id, number)
);

CREATE TABLE IF NOT EXISTS bookings (
    id          BIGSERIAL PRIMARY KEY,
    user_id     BIGINT NOT NULL,
    room_id     INT NOT NULL REFERENCES rooms(id),
    check_in    DATE NOT NULL,
    check_out   DATE NOT NULL CHECK (check_out > check_in),
    status      TEXT NOT NULL DEFAULT 'pending'
                CHECK (status IN ('pending', 'confirmed', 'cancelled')),
    voucher_key TEXT,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    -- the database itself rejects overlapping bookings of one room
    EXCLUDE USING gist (room_id WITH =, daterange(check_in, check_out) WITH &&)
        WHERE (status <> 'cancelled')
);

CREATE TABLE IF NOT EXISTS reviews (
    id              BIGSERIAL PRIMARY KEY,
    hotel_id        INT NOT NULL REFERENCES hotels(id) ON DELETE CASCADE,
    user_id         BIGINT NOT NULL,
    rating          SMALLINT NOT NULL CHECK (rating BETWEEN 1 AND 5),
    original_text   TEXT NOT NULL,
    source_language TEXT,
    translated_text TEXT,
    translated_at   TIMESTAMPTZ,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);

INSERT INTO hotels (name, city, stars) VALUES
    ('Alatau Grand', 'Almaty', 5),
    ('Esil Riverside', 'Astana', 4),
    ('Caspian View', 'Aktau', 3)
ON CONFLICT (name) DO NOTHING;

INSERT INTO rooms (hotel_id, number, kind, price_per_night)
SELECT h.id, r.number, r.kind, r.price
FROM hotels h
CROSS JOIN (VALUES ('101', 'standard', 25000), ('102', 'standard', 25000),
                   ('201', 'deluxe', 45000), ('301', 'suite', 80000)) AS r(number, kind, price)
ON CONFLICT (hotel_id, number) DO NOTHING;
"""
