// Shared building blocks. Text from the server is always inserted as text nodes, never as HTML.

export const session = {
  get() { return JSON.parse(sessionStorage.getItem("session") || "null"); },
  set(value) { sessionStorage.setItem("session", JSON.stringify(value)); },
  clear() { sessionStorage.removeItem("session"); },
};

export const KINDS = {
  standard: { name: "Стандарт", about: "Уютный номер для короткой поездки или командировки." },
  deluxe: { name: "Делюкс", about: "Больше пространства, рабочая зона и лучший вид." },
  suite: { name: "Люкс", about: "Отдельная гостиная и всё для долгого отдыха." },
};
export const STATUSES = { pending: "Ожидает", confirmed: "Подтверждена", cancelled: "Отменена" };
export const AMENITIES = {
  wifi: "Wi-Fi", breakfast: "Завтрак", spa: "Спа", pool: "Бассейн",
  parking: "Парковка", gym: "Фитнес-зал", conference: "Конференц-зал", sea: "У моря",
};
const CITIES = {
  Almaty: "Алматы", Astana: "Астана", Aktau: "Актау",
  Turkistan: "Туркестан", Burabay: "Бурабай", Shymkent: "Шымкент",
};
export const cityName = (city) => CITIES[city] || city;

const MESSAGES = {
  "invalid email or password": "Неверный email или пароль",
  "email already registered": "Этот email уже зарегистрирован",
  "room is already booked for these dates": "Номер уже занят на эти даты",
  "there are bookings for it": "Нельзя удалить: есть связанные брони",
  "hotel with this name already exists": "Отель с таким названием уже есть",
  "room number already exists": "Такой номер комнаты уже есть",
  "review saved but not queued for translation": "Отзыв сохранён, но перевод не запущен",
  "hotel not found": "Отель не найден",
};

export function h(tag, props = {}, ...children) {
  const node = document.createElement(tag);
  for (const [key, value] of Object.entries(props)) {
    if (value === null || value === undefined || value === false) continue;
    if (key.startsWith("on")) node.addEventListener(key.slice(2), value);
    else if (key === "class") node.className = value;
    else if (key in node && typeof value !== "string") node[key] = value;
    else node.setAttribute(key, value);
  }
  node.append(...children.flat(Infinity).filter((c) => c !== null && c !== undefined && c !== false));
  return node;
}

// Line icons, 24x24, drawn with the current text colour.
const ICONS = {
  pin: "M12 21s-7-5.7-7-11a7 7 0 0 1 14 0c0 5.3-7 11-7 11Z M12 12.5a2.5 2.5 0 1 0 0-5 2.5 2.5 0 0 0 0 5Z",
  calendar: "M4 6h16v15H4Z M4 10h16 M8 3v4 M16 3v4",
  search: "M11 18a7 7 0 1 0 0-14 7 7 0 0 0 0 14Z M21 21l-5-5",
  user: "M12 12a4 4 0 1 0 0-8 4 4 0 0 0 0 8Z M4 21c1-4 4.5-6 8-6s7 2 8 6",
  check: "M4 12.5l5 5L20 6.5",
  arrow: "M5 12h14 M13 6l6 6-6 6",
  wifi: "M2 9c6-5 14-5 20 0 M5.5 12.5c4-3.3 9-3.3 13 0 M9 16c2-1.5 4-1.5 6 0 M12 19.5h.01",
  breakfast: "M4 9h13v5a5 5 0 0 1-5 5H9a5 5 0 0 1-5-5Z M17 10h2a2.5 2.5 0 0 1 0 5h-2 M8 3v3 M12 3v3",
  spa: "M12 20c-5 0-9-3-9-8 5 0 9 3 9 8Zm0 0c5 0 9-3 9-8-5 0-9 3-9 8Zm0-6c-3-2-3-7 0-10 3 3 3 8 0 10Z",
  pool: "M2 17c2 0 2 1.5 5 1.5s3-1.5 5-1.5 2 1.5 5 1.5 3-1.5 5-1.5 M8 14V5a2 2 0 0 1 4 0 M16 14V5a2 2 0 0 1 4 0 M8 9h8",
  parking: "M5 3h14v18H5Z M10 17V7h3a3 3 0 0 1 0 6h-3",
  gym: "M3 9v6 M6 6v12 M18 6v12 M21 9v6 M6 12h12",
  conference: "M3 4h18v11H3Z M8 21l4-6 4 6",
  sea: "M2 8c2 0 2 2 5 2s3-2 5-2 2 2 5 2 3-2 5-2 M2 15c2 0 2 2 5 2s3-2 5-2 2 2 5 2 3-2 5-2",
  chart: "M4 4v16h16 M8 16v-5 M12 16V8 M16 16v-3",
  hotel: "M4 21V4h11v17 M15 9h5v12 M8 8h3 M8 12h3 M8 16h3 M2 21h20",
  ticket: "M3 7h18v3a2 2 0 0 0 0 4v3H3v-3a2 2 0 0 0 0-4Z M14 7v10",
  chat: "M4 5h16v11H9l-5 4Z",
  users: "M9 11a3.5 3.5 0 1 0 0-7 3.5 3.5 0 0 0 0 7Z M2 20c1-3.5 4-5 7-5s6 1.5 7 5 M16 4.5a3.5 3.5 0 0 1 0 6 M18 15.5c2 .7 3.3 2.2 4 4.5",
  plus: "M12 5v14 M5 12h14",
  edit: "M4 20h4L19 9l-4-4L4 16Z M13 7l4 4",
  trash: "M4 7h16 M9 7V4h6v3 M6 7l1 14h10l1-14",
  close: "M6 6l12 12 M18 6L6 18",
  globe: "M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18Z M3 12h18 M12 3c3 3 3 15 0 18 M12 3c-3 3-3 15 0 18",
  bolt: "M13 2 4 14h6l-1 8 9-12h-6Z",
};

export function icon(name, size = 18) {
  const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  const attrs = {
    viewBox: "0 0 24 24", width: size, height: size, fill: "none", stroke: "currentColor",
    "stroke-width": "1.8", "stroke-linecap": "round", "stroke-linejoin": "round", "aria-hidden": "true",
  };
  for (const [key, value] of Object.entries(attrs)) svg.setAttribute(key, value);
  const path = document.createElementNS("http://www.w3.org/2000/svg", "path");
  path.setAttribute("d", ICONS[name] || ICONS.check);
  svg.append(path);
  return svg;
}

let toastTimer;
export function toast(text, isError = false) {
  const box = document.getElementById("toast");
  box.textContent = text;
  box.className = "show" + (isError ? " error" : "");
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => { box.className = ""; }, 3800);
}

export async function api(path, { method = "GET", body } = {}) {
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

/** Runs an action and reports its error to the user. Blocks the button while it works. */
export async function run(action, button) {
  if (button) button.disabled = true;
  try { await action(); } catch (error) { toast(error.message, true); }
  if (button) button.disabled = false;
}

export function modal(title, ...content) {
  const close = () => dialog.close();
  const dialog = h("dialog", { class: "modal", "aria-label": title },
    h("div", { class: "modal-head" }, h("h2", {}, title),
      h("button", { type: "button", class: "icon-btn", "aria-label": "Закрыть", onclick: close }, icon("close"))),
    ...content);
  dialog.addEventListener("close", () => dialog.remove());
  dialog.addEventListener("click", (event) => { if (event.target === dialog) close(); });
  document.body.append(dialog);
  dialog.showModal();
  return close;
}

export function confirmDialog(title, text, action, label = "Подтвердить") {
  const yes = h("button", { type: "button", class: "btn danger", onclick: () => run(async () => {
    await action();
    close();
  }, yes) }, label);
  const close = modal(title, h("p", { class: "muted" }, text),
    h("div", { class: "actions" },
      h("button", { type: "button", class: "btn secondary", onclick: () => close() }, "Не сейчас"), yes));
}

export const money = (value) => `${Number(value || 0).toLocaleString("ru-RU")} ₸`;
export const day = (iso) => new Date(iso.length === 10 ? `${iso}T00:00` : iso)
  .toLocaleDateString("ru-RU", { day: "numeric", month: "short", year: "numeric" });
export const isoDay = (offset) => new Date(Date.now() + offset * 864e5).toLocaleDateString("sv-SE");
export const nights = (from, to) => Math.round((new Date(to) - new Date(from)) / 864e5) || 0;
export const plural = (n, one, few, many) => {
  const tail = n % 100;
  if (tail > 10 && tail < 20) return `${n} ${many}`;
  return `${n} ${n % 10 === 1 ? one : n % 10 >= 2 && n % 10 <= 4 ? few : many}`;
};

export const stars = (n) => h("span", { class: "stars", title: `${n} из 5`, "aria-label": `${n} из 5` },
  "★".repeat(n), h("i", {}, "★".repeat(5 - n)));
export const rating = (value, count) => (value
  ? h("span", { class: "rating" }, h("b", {}, Number(value).toFixed(1)),
    h("span", { class: "muted" }, plural(count, "отзыв", "отзыва", "отзывов")))
  : h("span", { class: "muted" }, "Пока без отзывов"));
export const badge = (status) => h("span", { class: `badge ${status}` }, STATUSES[status]);
export const field = (label, control) => h("label", { class: "field" }, h("span", {}, label), control);
export const values = (form) => Object.fromEntries(new FormData(form));
export const select = (props, options, selected) => {
  const node = h("select", props, options.map(([value, text]) => h("option", { value: String(value) }, text)));
  if (selected !== undefined) node.value = String(selected);
  return node;
};
export const empty = (title, text, action) => h("div", { class: "empty" },
  h("h3", {}, title), text && h("p", { class: "muted" }, text), action);

export function table(head, rows) {
  if (!rows.length) return empty("Пока пусто");
  return h("div", { class: "table" }, h("table", {},
    h("thead", {}, h("tr", {}, head.map((t) => h("th", {}, t)))),
    h("tbody", {}, rows.map((cells) => h("tr", {}, cells.map((c) => h("td", {}, c)))))));
}
