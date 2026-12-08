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
ALTER TABLE hotels ADD COLUMN IF NOT EXISTS address TEXT NOT NULL DEFAULT '';
ALTER TABLE hotels ADD COLUMN IF NOT EXISTS amenities TEXT[] NOT NULL DEFAULT '{}';
ALTER TABLE hotels ADD COLUMN IF NOT EXISTS image_url TEXT NOT NULL DEFAULT '';

-- Demo data is added only to an empty database, so the administrator's changes survive restarts.
WITH new_hotels AS (
    INSERT INTO hotels (name, city, stars, address, amenities, description)
    SELECT name, city, stars, address, string_to_array(amenities, ','), description FROM (VALUES
        ('Alatau Grand', 'Almaty', 5, 'пр. Достык, 240', 'wifi,breakfast,spa,pool,parking,gym',
         'Отель у подножия гор: спа-центр, крытый бассейн и вид на Заилийский Алатау. '
         'До катка Медеу двадцать минут на машине.'),
        ('Esil Riverside', 'Astana', 4, 'наб. Есиля, 8', 'wifi,breakfast,parking,gym,conference',
         'Современный отель на набережной в пешей доступности от делового центра '
         'и монумента Байтерек.'),
        ('Caspian View', 'Aktau', 3, '14-й микрорайон, 12', 'wifi,breakfast,parking,sea',
         'Тихий отель на берегу Каспия: завтрак на террасе и собственный спуск к морю.'),
        ('Turkistan Palace', 'Turkistan', 5, 'ул. Тауке хана, 3',
         'wifi,breakfast,spa,pool,parking',
         'Восточная архитектура и внутренний двор с фонтанами рядом с мавзолеем '
         'Ходжи Ахмеда Ясави.'),
        ('Burabay Pines', 'Burabay', 4, 'ул. Кенесары, 45', 'wifi,breakfast,spa,parking',
         'Деревянные корпуса среди соснового леса на берегу озера. Прогулочные тропы '
         'начинаются от крыльца.'),
        ('Shymkent Garden', 'Shymkent', 4, 'пр. Тауке хана, 31',
         'wifi,breakfast,pool,parking,conference',
         'Зелёный городской отель с летним бассейном и чайханой в саду.')
    ) AS demo(name, city, stars, address, amenities, description)
    WHERE NOT EXISTS (SELECT 1 FROM hotels)
    RETURNING id, stars
)
INSERT INTO rooms (hotel_id, number, kind, price_per_night)
SELECT h.id, r.number, r.kind, r.price + (h.stars - 3) * r.step
FROM new_hotels h
CROSS JOIN (VALUES ('101', 'standard', 18000, 5000), ('102', 'standard', 18000, 5000),
                   ('201', 'deluxe', 32000, 9000), ('301', 'suite', 55000, 15000))
     AS r(number, kind, price, step);
"""
