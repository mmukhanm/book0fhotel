"use strict";
// Single-page site. All text from the server is inserted as text nodes, never as HTML.

const app = document.getElementById("app");
const nav = document.getElementById("nav");

const session = {
  get() { return JSON.parse(sessionStorage.getItem("session") || "null"); },
  set(value) { sessionStorage.setItem("session", JSON.stringify(value)); },
  clear() { sessionStorage.removeItem("session"); },
};

const MESSAGES = {
  "invalid email or password": "Неверный email или пароль",
  "email already registered": "Этот email уже зарегистрирован",
  "room is already booked for these dates": "Номер уже занят на эти даты",
  "there are bookings for it": "Нельзя удалить: есть связанные брони",
  "hotel with this name already exists": "Отель с таким названием уже есть",
  "room number already exists": "Такой номер комнаты уже есть",
  "review saved but not queued for translation": "Отзыв сохранён, но перевод не запущен",
};
const KINDS = { standard: "Стандарт", deluxe: "Делюкс", suite: "Люкс" };
const STATUSES = { pending: "ожидает", confirmed: "подтверждена", cancelled: "отменена" };

function h(tag, props = {}, ...children) {
  const node = document.createElement(tag);
  for (const [key, value] of Object.entries(props)) {
    if (value === null || value === undefined || value === false) continue;
    if (key.startsWith("on")) node.addEventListener(key.slice(2), value);
    else if (key === "class") node.className = value;
    else if (key in node && typeof value !== "string") node[key] = value;
    else node.setAttribute(key, value);
  }
  node.append(...children.flat().filter((c) => c !== null && c !== undefined && c !== false));
  return node;
}

let toastTimer;
function toast(text, isError = false) {
  const box = document.getElementById("toast");
  box.textContent = text;
  box.className = "show" + (isError ? " error" : "");
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => { box.className = ""; }, 3500);
}

async function api(path, { method = "GET", body } = {}) {
  const headers = {};
  const current = session.get();
  if (current) headers.Authorization = `Bearer ${current.token}`;
  if (body) headers["Content-Type"] = "application/json";
  const response = await fetch(path, { method, headers, body: body && JSON.stringify(body) });
  const data = await response.json().catch(() => null);
  if (response.ok) return data;
  if (response.status === 401 && current) {
    session.clear();
    location.hash = "#/login";
    throw new Error("Сессия закончилась, войдите снова");
  }
  const detail = data && data.detail;
  throw new Error(MESSAGES[detail] || (typeof detail === "string" ? detail : "Проверьте введённые данные"));
}

/** Runs an action and reports its error to the user. */
async function run(action) {
  try { await action(); } catch (error) { toast(error.message, true); }
}

const money = (value) => `${Number(value || 0).toLocaleString("ru-RU")} ₸`;
const day = (iso) => new Date(iso).toLocaleDateString("ru-RU");
const stars = (n) => h("span", { class: "stars", title: `${n} из 5` }, "★".repeat(n));
const badge = (status) => h("span", { class: `badge ${status}` }, STATUSES[status]);
const isoDay = (offset) => new Date(Date.now() + offset * 864e5).toLocaleDateString("sv-SE");
const field = (label, control) => h("label", {}, label, control);
const values = (form) => Object.fromEntries(new FormData(form));

function cover(hotel, height) {
  const hue = (hotel.id * 67 + 150) % 360;
  const box = h("div", { class: "cover" }, hotel.name.slice(0, 1));
  box.style.background = `linear-gradient(135deg, hsl(${hue} 45% 22%), hsl(${(hue + 40) % 360} 55% 42%))`;
  if (height) box.style.height = height;
  return box;
}

function table(head, rows) {
  if (!rows.length) return h("div", { class: "card empty" }, "Пока пусто");
  return h("div", { class: "table" }, h("table", {},
    h("thead", {}, h("tr", {}, head.map((t) => h("th", {}, t)))),
    h("tbody", {}, rows.map((cells) => h("tr", {}, cells.map((c) => h("td", {}, c)))))));
}

// ---------- guest pages ----------
async function homePage() {
  const hotels = await api("/api/hotels");
  const list = h("div", { class: "grid" });
  const search = h("input", { type: "search", placeholder: "Название или город", "aria-label": "Поиск" });
  const city = h("select", { "aria-label": "Город" }, h("option", { value: "" }, "Все города"),
    [...new Set(hotels.map((x) => x.city))].map((c) => h("option", { value: c }, c)));

  function draw() {
    const query = search.value.toLowerCase();
    const found = hotels.filter((x) => (!city.value || x.city === city.value)
      && `${x.name} ${x.city}`.toLowerCase().includes(query));
    list.replaceChildren(...found.map((x) => h("a", { class: "card", href: `#/hotel/${x.id}` },
      cover(x),
      h("div", { class: "body" },
        h("div", { class: "row" }, h("h3", {}, x.name), stars(x.stars)),
        h("div", { class: "muted" }, x.city, x.rating ? ` · ${x.rating} из 5 (${x.reviews_count})` : " · пока без отзывов"),
        h("div", {}, x.description),
        h("div", { class: "price" }, x.price_from ? `от ${money(x.price_from)}` : "нет номеров")))));
    if (!found.length) list.replaceChildren(h("div", { class: "card empty" }, "Ничего не найдено"));
  }
  search.addEventListener("input", draw);
  city.addEventListener("change", draw);
  draw();
  return [h("section", { class: "hero" },
    h("div", { class: "tag" }, "// отели Казахстана"),
    h("h1", {}, "Найдите номер на нужные даты"),
    h("div", { class: "muted" }, "Бронирование онлайн, ваучер приходит в личный кабинет."),
    h("div", { class: "filters" }, search, city)), list];
}

async function hotelPage(id) {
  const [hotel, reviews] = await Promise.all([api(`/api/hotels/${id}`), api(`/api/hotels/${id}/reviews`)]);
  const checkIn = h("input", { type: "date", value: isoDay(1), min: isoDay(0) });
  const checkOut = h("input", { type: "date", value: isoDay(3), min: isoDay(1) });
  const rooms = h("div", { class: "stack" });

  async function drawRooms() {
    const nights = Math.round((new Date(checkOut.value) - new Date(checkIn.value)) / 864e5);
    if (!(nights > 0)) {
      rooms.replaceChildren(h("div", { class: "card empty" }, "Дата выезда должна быть позже заезда"));
      return;
    }
    const list = await api(`/api/hotels/${id}/rooms?check_in=${checkIn.value}&check_out=${checkOut.value}`);
    rooms.replaceChildren(...list.map((room) => h("div", { class: "card row" },
      h("div", {}, h("h3", {}, `${KINDS[room.kind] || room.kind} · №${room.number}`),
        h("div", { class: "muted" }, `${money(room.price_per_night)} за ночь`)),
      h("div", { class: "row" },
        h("div", { class: "price" }, money(room.price_per_night * nights)),
        h("button", { class: "btn", disabled: !room.available, onclick: () => book(room.id) },
          room.available ? "Забронировать" : "Занят")))));
    if (!list.length) rooms.replaceChildren(h("div", { class: "card empty" }, "В отеле пока нет номеров"));
  }

  function book(roomId) {
    if (!session.get()) { location.hash = "#/login"; toast("Войдите, чтобы забронировать"); return; }
    run(async () => {
      await api("/api/bookings", { method: "POST",
        body: { room_id: roomId, check_in: checkIn.value, check_out: checkOut.value } });
      toast("Бронь создана");
      location.hash = "#/bookings";
    });
  }
  checkIn.addEventListener("change", () => run(drawRooms));
  checkOut.addEventListener("change", () => run(drawRooms));
  await drawRooms();

  const reviewForm = session.get()
    ? h("form", { class: "card stack", onsubmit: (event) => {
        event.preventDefault();
        const data = values(event.target);
        run(async () => {
          await api(`/api/hotels/${id}/reviews`, { method: "POST",
            body: { rating: Number(data.rating), text: data.text } });
          toast("Спасибо за отзыв");
          await render();
        });
      } },
      field("Оценка", h("select", { name: "rating" },
        [5, 4, 3, 2, 1].map((n) => h("option", { value: String(n) }, `${n} из 5`)))),
      h("textarea", { name: "text", required: true, minlength: "3", maxlength: "2000",
        placeholder: "Напишите на любом языке — мы переведём", "aria-label": "Текст отзыва" }),
      h("div", {}, h("button", { class: "btn" }, "Отправить отзыв")))
    : h("div", { class: "card muted" }, h("a", { href: "#/login", class: "tag" }, "Войдите"), ", чтобы оставить отзыв.");

  return [
    h("a", { href: "#/", class: "tag" }, "← все отели"),
    h("div", { class: "card", }, cover(hotel, "200px"),
      h("div", { class: "stack" }, h("div", { class: "row" }, h("h1", {}, hotel.name), stars(hotel.stars)),
        h("div", { class: "muted" }, hotel.city), h("div", {}, hotel.description))),
    h("h2", {}, "Свободные номера"),
    h("div", { class: "filters" }, field("Заезд", checkIn), field("Выезд", checkOut)),
    rooms,
    h("h2", {}, "Отзывы гостей"),
    h("div", { class: "stack" }, reviewForm, reviews.map((r) => h("div", { class: "card stack" },
      h("div", { class: "row" }, stars(r.rating),
        h("span", { class: "tag" }, r.translated_text ? `переведено с ${r.source_language}` : "перевод готовится")),
      h("div", {}, r.translated_text || r.original_text),
      r.translated_text && h("div", { class: "muted" }, `Оригинал: ${r.original_text}`)))),
  ];
}

function loginPage() {
  let register = false;
  const title = h("h1", {}, "Вход");
  const submit = h("button", { class: "btn" }, "Войти");
  const toggle = h("button", { type: "button", class: "btn ghost", onclick: () => {
    register = !register;
    title.textContent = register ? "Регистрация" : "Вход";
    submit.textContent = register ? "Создать аккаунт" : "Войти";
    toggle.textContent = register ? "У меня уже есть аккаунт" : "Создать аккаунт";
  } }, "Создать аккаунт");
  const form = h("form", { class: "card auth", onsubmit: (event) => {
    event.preventDefault();
    const body = values(event.target);
    run(async () => {
      if (register) await api("/auth/register", { method: "POST", body });
      const result = await api("/auth/login", { method: "POST", body });
      session.set({ token: result.access_token, role: result.role, email: body.email });
      location.hash = result.role === "admin" ? "#/admin" : "#/";
    });
  } },
    title,
    field("Email", h("input", { name: "email", type: "email", required: true, autocomplete: "username" })),
    field("Пароль (не короче 8 символов)",
      h("input", { name: "password", type: "password", required: true, minlength: "8", autocomplete: "current-password" })),
    submit, toggle);
  return [form];
}

async function bookingsPage() {
  const list = await api("/api/bookings");
  // The worker confirms a booking within seconds: refresh while something is pending.
  if (list.some((b) => b.status === "pending")) {
    setTimeout(() => { if (location.hash === "#/bookings") render(); }, 3000);
  }
  return [h("h1", {}, "Мои брони"), h("div", { class: "stack" },
    list.map((b) => h("div", { class: "card row" },
      h("div", {}, h("h3", {}, b.hotel),
        h("div", { class: "muted" }, `${KINDS[b.room_kind] || b.room_kind} №${b.room_number} · ${day(b.check_in)} — ${day(b.check_out)}`),
        badge(b.status)),
      h("div", { class: "row" }, h("div", { class: "price" }, money(b.total)),
        b.voucher_url && b.status === "confirmed" &&
          h("a", { class: "btn ghost small", href: b.voucher_url, target: "_blank", rel: "noopener" }, "Ваучер"),
        b.status !== "cancelled" && h("button", { class: "btn danger small", onclick: () => cancel(b.id) }, "Отменить")))),
    !list.length && h("div", { class: "card empty" }, "Броней пока нет"))];
}

function cancel(id) {
  if (!confirm(`Отменить бронь №${id}?`)) return;
  run(async () => {
    await api(`/api/bookings/${id}`, { method: "DELETE" });
    toast("Бронь отменена");
    await render();
  });
}

// ---------- administration ----------
function remove(path, what) {
  if (!confirm(`Удалить ${what}?`)) return;
  run(async () => {
    await api(path, { method: "DELETE" });
    toast("Удалено");
    await render();
  });
}

async function adminOverview() {
  const s = await api("/api/admin/stats");
  const items = [["Выручка по подтверждённым", money(s.revenue)], ["Подтверждённые брони", s.confirmed],
    ["Ожидают", s.pending], ["Отменены", s.cancelled], ["Отели", s.hotels], ["Номера", s.rooms],
    ["Отзывы", s.reviews], ["Средняя оценка", s.rating ?? "—"], ["Без перевода", s.untranslated]];
  return [h("h1", {}, "Обзор"), h("div", { class: "stats" },
    items.map(([label, value]) => h("div", { class: "card stat" }, h("span", { class: "muted" }, label), h("b", {}, String(value)))))];
}

async function adminHotels() {
  const hotels = await api("/api/hotels");
  const rooms = await Promise.all(hotels.map((x) => api(`/api/hotels/${x.id}/rooms`)));

  const addHotel = h("form", { class: "card inline", onsubmit: (event) => {
    event.preventDefault();
    const data = values(event.target);
    run(async () => {
      await api("/api/admin/hotels", { method: "POST", body: { ...data, stars: Number(data.stars) } });
      toast("Отель добавлен");
      await render();
    });
  } },
    field("Название", h("input", { name: "name", required: true, minlength: "2" })),
    field("Город", h("input", { name: "city", required: true, minlength: "2" })),
    field("Звёзды", h("select", { name: "stars" }, [5, 4, 3, 2, 1].map((n) => h("option", { value: String(n) }, String(n))))),
    field("Описание", h("input", { name: "description", maxlength: "1000" })),
    h("button", { class: "btn" }, "Добавить отель"));

  const blocks = hotels.map((hotel, i) => {
    const addRoom = h("form", { class: "inline", onsubmit: (event) => {
      event.preventDefault();
      const data = values(event.target);
      run(async () => {
        await api(`/api/admin/hotels/${hotel.id}/rooms`, { method: "POST",
          body: { ...data, price_per_night: Number(data.price_per_night) } });
        toast("Номер добавлен");
        await render();
      });
    } },
      field("№", h("input", { name: "number", required: true, size: "6" })),
      field("Тип", h("select", { name: "kind" }, Object.entries(KINDS).map(([v, t]) => h("option", { value: v }, t)))),
      field("Цена за ночь, ₸", h("input", { name: "price_per_night", type: "number", min: "1", required: true })),
      h("button", { class: "btn ghost" }, "Добавить номер"));

    const rows = rooms[i].map((room) => {
      const price = h("input", { type: "number", min: "1", value: String(room.price_per_night), "aria-label": `Цена номера ${room.number}` });
      return [room.number, KINDS[room.kind] || room.kind, price, h("div", { class: "row" },
        h("button", { class: "btn small", onclick: () => run(async () => {
          await api(`/api/admin/rooms/${room.id}`, { method: "PATCH", body: { price_per_night: Number(price.value) } });
          toast("Цена обновлена");
        }) }, "Сохранить"),
        h("button", { class: "btn danger small", onclick: () => remove(`/api/admin/rooms/${room.id}`, `номер ${room.number}`) }, "Удалить"))];
    });
    return h("div", { class: "card stack" },
      h("div", { class: "row" }, h("h3", {}, `${hotel.name} · ${hotel.city}`),
        h("button", { class: "btn danger small", onclick: () => remove(`/api/admin/hotels/${hotel.id}`, `отель «${hotel.name}»`) }, "Удалить отель")),
      table(["номер", "тип", "цена, ₸", ""], rows), addRoom);
  });
  return [h("h1", {}, "Отели и номера"), h("div", { class: "stack" }, addHotel, blocks)];
}

async function adminBookings() {
  const [bookings, users] = await Promise.all([api("/api/admin/bookings"), api("/auth/users")]);
  const emails = Object.fromEntries(users.map((u) => [u.id, u.email]));
  return [h("h1", {}, "Брони"), table(["№", "гость", "отель", "номер", "даты", "сумма", "статус", ""],
    bookings.map((b) => [String(b.id), emails[b.user_id] || `id ${b.user_id}`, b.hotel, b.room_number,
      `${day(b.check_in)} — ${day(b.check_out)}`, money(b.total), badge(b.status),
      b.status !== "cancelled" ? h("button", { class: "btn danger small", onclick: () => cancel(b.id) }, "Отменить") : ""]))];
}

async function adminReviews() {
  const reviews = await api("/api/admin/reviews");
  return [h("h1", {}, "Отзывы"), table(["отель", "оценка", "оригинал", "перевод", ""],
    reviews.map((r) => [r.hotel, stars(r.rating), r.original_text,
      r.translated_text || h("span", { class: "badge pending" }, "готовится"),
      h("button", { class: "btn danger small", onclick: () => remove(`/api/admin/reviews/${r.id}`, "отзыв") }, "Удалить")]))];
}

async function adminUsers() {
  const users = await api("/auth/users");
  return [h("h1", {}, "Пользователи"), table(["id", "email", "роль", "зарегистрирован"],
    users.map((u) => [String(u.id), u.email, u.role === "admin" ? "администратор" : "гость", day(u.created_at)]))];
}

const ADMIN = {
  "#/admin": ["обзор", adminOverview], "#/admin/hotels": ["отели", adminHotels],
  "#/admin/bookings": ["брони", adminBookings], "#/admin/reviews": ["отзывы", adminReviews],
  "#/admin/users": ["пользователи", adminUsers],
};

// ---------- router ----------
function drawNav() {
  const current = session.get();
  const link = (href, text) => h("a", { href, class: location.hash === href ? "active" : null }, text);
  nav.replaceChildren(...[
    link("#/", "Отели"),
    current && link("#/bookings", "Мои брони"),
    current?.role === "admin" && link("#/admin", "Админ-панель"),
    current ? h("button", { onclick: () => { session.clear(); location.hash = "#/"; render(); } }, `Выйти (${current.email})`)
      : link("#/login", "Войти"),
  ].filter(Boolean));
}

let renderId = 0;
async function render() {
  const id = ++renderId;
  const hash = location.hash || "#/";
  const current = session.get();
  drawNav();
  try {
    let content;
    const hotel = hash.match(/^#\/hotel\/(\d+)$/);
    if (hotel) content = await hotelPage(hotel[1]);
    else if (hash === "#/login") content = loginPage();
    else if (hash === "#/bookings") content = current ? await bookingsPage() : loginPage();
    else if (ADMIN[hash]) {
      // The server checks the role on every admin request; this only hides the menu.
      if (current?.role !== "admin") content = loginPage();
      else content = [h("div", { class: "admin" },
        h("aside", { class: "side" }, Object.entries(ADMIN).map(([href, [label]]) =>
          h("a", { href, class: href === hash ? "active" : null }, label))),
        h("div", {}, await ADMIN[hash][1]()))];
    } else content = await homePage();
    if (id === renderId) app.replaceChildren(...content);
  } catch (error) {
    if (id === renderId) app.replaceChildren(h("div", { class: "card empty" }, error.message));
  }
}

window.addEventListener("hashchange", render);
render();
