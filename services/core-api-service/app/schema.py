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

ALTER TABLE hotels ADD COLUMN IF NOT EXISTS description TEXT NOT NULL DEFAULT '';

-- Demo data is added only to an empty database, so the administrator's changes survive restarts.
WITH new_hotels AS (
    INSERT INTO hotels (name, city, stars, description)
    SELECT * FROM (VALUES
        ('Alatau Grand', 'Almaty', 5, 'Отель у подножия гор: спа, ресторан и вид на Заилийский Алатау.'),
        ('Esil Riverside', 'Astana', 4, 'На набережной Есиля, в пешей доступности от делового центра.'),
        ('Caspian View', 'Aktau', 3, 'Тихий отель на берегу Каспия с завтраком на террасе.')
    ) AS demo(name, city, stars, description)
    WHERE NOT EXISTS (SELECT 1 FROM hotels)
    RETURNING id
)
INSERT INTO rooms (hotel_id, number, kind, price_per_night)
SELECT h.id, r.number, r.kind, r.price
FROM new_hotels h
CROSS JOIN (VALUES ('101', 'standard', 25000), ('102', 'standard', 25000),
                   ('201', 'deluxe', 45000), ('301', 'suite', 80000)) AS r(number, kind, price);
"""
