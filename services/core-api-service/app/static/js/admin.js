// Administrator's panel. The server checks the role on every request; the menu here only hides pages.
import { hotelImage } from "./art.js";
import {
  AMENITIES, KINDS, STATUSES, api, badge, cityName, confirmDialog, day, empty, field, h, icon, modal,
  money, plural, run, select, stars, table, toast, values,
} from "./ui.js";

const head = (title, text, action) => h("div", { class: "admin-head" },
  h("div", {}, h("h1", {}, title), text && h("p", { class: "muted" }, text)), action);

const remove = (path, title, text, rerender) => confirmDialog(title, text, async () => {
  await api(path, { method: "DELETE" });
  toast("Удалено");
  rerender();
}, "Удалить");

const short = (value) => (value >= 1e6 ? `${+(value / 1e6).toFixed(1)} млн` : value >= 1e3
  ? `${+(value / 1e3).toFixed(0)} тыс.` : String(value));

/** Tooltip shared by both charts; shown on hover and on keyboard focus. */
function hint(mark, tip, text) {
  const show = () => {
    tip.textContent = text;
    const box = tip.parentElement.getBoundingClientRect();
    const at = mark.getBoundingClientRect();
    tip.classList.add("show");
    const half = tip.offsetWidth / 2;
    tip.style.left = `${Math.min(Math.max(at.left - box.left + at.width / 2, half), box.width - half)}px`;
    tip.style.top = `${at.top - box.top - 8}px`;
  };
  const hide = () => tip.classList.remove("show");
  mark.tabIndex = 0;
  mark.setAttribute("aria-label", text);
  mark.addEventListener("mouseenter", show);
  mark.addEventListener("focus", show);
  mark.addEventListener("mouseleave", hide);
  mark.addEventListener("blur", hide);
}

const chartCard = (title, plot, headers, rows) => h("section", { class: "card chart-card" },
  h("h3", {}, title), plot,
  h("details", {}, h("summary", {}, "Показать таблицей"), table(headers, rows)));

function dailyChart(daily) {
  const max = Math.max(...daily.map((d) => d.bookings), 1);
  const tip = h("div", { class: "tip", role: "status" });
  const label = (iso) => new Date(`${iso}T00:00`).toLocaleDateString("ru-RU", { day: "numeric", month: "short" });
  const columns = daily.map((d, i) => {
    const bar = h("i", {});
    bar.style.height = `${(d.bookings / max) * 100}%`;
    const column = h("div", { class: "column" },
      h("div", { class: "column-plot" }, bar),
      h("span", {}, i % 3 === (daily.length - 1) % 3 ? label(d.day) : ""));
    hint(column, tip, `${label(d.day)}: ${plural(d.bookings, "бронь", "брони", "броней")}`);
    return column;
  });
  return chartCard("Новые брони за 14 дней",
    h("div", { class: "plot" }, h("span", { class: "axis-max" }, String(max)), h("div", { class: "columns" }, columns), tip),
    ["День", "Броней"], daily.map((d) => [label(d.day), String(d.bookings)]));
}

function revenueChart(list) {
  const max = Math.max(...list.map((x) => x.revenue), 1);
  const tip = h("div", { class: "tip", role: "status" });
  const rows = list.map((x) => {
    const bar = h("i", {});
    bar.style.width = `${(x.revenue / max) * 100}%`;
    const row = h("div", { class: "hbar" }, h("span", { class: "hbar-name" }, x.hotel),
      h("div", { class: "hbar-track" }, bar), h("b", {}, short(x.revenue)));
    hint(row, tip, `${x.hotel}: ${money(x.revenue)}`);
    return row;
  });
  return chartCard("Выручка по отелям, ₸", h("div", { class: "plot" }, h("div", { class: "hbars" }, rows), tip),
    ["Отель", "Выручка"], list.map((x) => [x.hotel, money(x.revenue)]));
}

async function overview() {
  const [stats, charts, bookings] = await Promise.all([
    api("/api/admin/stats"), api("/api/admin/charts"), api("/api/admin/bookings")]);
  const tile = (name, label, value, note) => h("div", { class: "card tile" },
    h("span", { class: "tile-icon" }, icon(name, 20)),
    h("span", { class: "muted" }, label), h("b", {}, String(value)), h("span", { class: "muted small-text" }, note));
  return [
    head("Обзор", "Как идут дела прямо сейчас"),
    h("div", { class: "tiles" },
      tile("chart", "Выручка", money(stats.revenue), "по подтверждённым броням"),
      tile("ticket", "Подтверждено", stats.confirmed, `ожидают: ${stats.pending} · отменены: ${stats.cancelled}`),
      tile("chat", "Средняя оценка", stats.rating ?? "—",
        `${plural(stats.reviews, "отзыв", "отзыва", "отзывов")} · без перевода: ${stats.untranslated}`),
      tile("hotel", "Отели", stats.hotels, plural(stats.rooms, "номер", "номера", "номеров"))),
    h("div", { class: "charts" }, dailyChart(charts.daily), revenueChart(charts.by_hotel)),
    h("div", { class: "between" }, h("h2", {}, "Последние брони"),
      h("a", { class: "link", href: "#/admin/bookings" }, "Все брони", icon("arrow", 16))),
    table(["№", "Отель", "Даты", "Сумма", "Статус"], bookings.slice(0, 5).map((b) =>
      [String(b.id), b.hotel, `${day(b.check_in)} — ${day(b.check_out)}`, money(b.total), badge(b.status)])),
  ];
}

function hotelForm(hotel, rerender) {
  const boxes = Object.entries(AMENITIES).map(([key, text]) => h("label", { class: "check" },
    h("input", { type: "checkbox", name: "amenity", value: key, checked: Boolean(hotel?.amenities.includes(key)) }), text));
  const input = (name, props = {}) => h("input", { name, value: hotel?.[name] ?? "", ...props });
  const description = h("textarea", { name: "description", maxlength: "1000", rows: "3" });
  description.value = hotel?.description ?? "";
  const save = h("button", { class: "btn" }, hotel ? "Сохранить" : "Добавить отель");

  const form = h("form", { class: "stack", onsubmit: (event) => {
    event.preventDefault();
    const data = values(event.target);
    delete data.amenity;
    const body = { ...data, stars: Number(data.stars), amenities: new FormData(event.target).getAll("amenity") };
    run(async () => {
      await api(hotel ? `/api/admin/hotels/${hotel.id}` : "/api/admin/hotels", { method: hotel ? "PUT" : "POST", body });
      close();
      toast(hotel ? "Изменения сохранены" : "Отель добавлен — теперь добавьте номера");
      rerender();
    }, save);
  } },
    h("div", { class: "form-grid" },
      field("Название", input("name", { required: true, minlength: "2", maxlength: "100" })),
      field("Город", input("city", { required: true, minlength: "2", maxlength: "60" })),
      field("Категория", select({ name: "stars" }, [5, 4, 3, 2, 1].map((n) => [n, plural(n, "звезда", "звезды", "звёзд")]), hotel?.stars ?? 4)),
      field("Адрес", input("address", { maxlength: "200" }))),
    field("Описание", description),
    field("Ссылка на фото (https://, можно оставить пустой)", input("image_url", { type: "url", pattern: "https://.*", maxlength: "500" })),
    h("fieldset", { class: "form-grid" }, h("legend", {}, "Удобства"), boxes),
    h("div", { class: "actions" }, h("button", { type: "button", class: "btn secondary", onclick: () => close() }, "Отмена"), save));
  const close = modal(hotel ? "Изменить отель" : "Новый отель", form);
}

const opened = new Set(); // hotels whose room list stays open after a refresh

async function hotelsAdmin(rerender) {
  const hotels = await api("/api/hotels");
  const rooms = await Promise.all(hotels.map((x) => api(`/api/hotels/${x.id}/rooms`)));

  const blocks = hotels.map((hotel, i) => {
    const addRoom = h("form", { class: "inline", onsubmit: (event) => {
      event.preventDefault();
      const data = values(event.target);
      run(async () => {
        await api(`/api/admin/hotels/${hotel.id}/rooms`, { method: "POST",
          body: { ...data, price_per_night: Number(data.price_per_night) } });
        toast("Номер добавлен");
        rerender();
      }, event.submitter);
    } },
      field("Номер", h("input", { name: "number", required: true, maxlength: "10", size: "6" })),
      field("Тип", select({ name: "kind" }, Object.entries(KINDS).map(([v, k]) => [v, k.name]))),
      field("Цена за ночь, ₸", h("input", { name: "price_per_night", type: "number", min: "1", required: true })),
      h("button", { class: "btn secondary" }, icon("plus", 16), "Добавить номер"));

    const rows = rooms[i].map((room) => {
      const price = h("input", { type: "number", min: "1", value: String(room.price_per_night), "aria-label": `Цена номера ${room.number}` });
      const save = h("button", { class: "btn secondary small", onclick: () => run(async () => {
        await api(`/api/admin/rooms/${room.id}`, { method: "PATCH", body: { price_per_night: Number(price.value) } });
        toast("Цена обновлена");
      }, save) }, "Сохранить");
      return [room.number, KINDS[room.kind]?.name || room.kind, price, h("div", { class: "row-actions" }, save,
        h("button", { class: "icon-btn danger", "aria-label": `Удалить номер ${room.number}`, onclick: () =>
          remove(`/api/admin/rooms/${room.id}`, "Удалить номер?", `${hotel.name}, №${room.number}`, rerender) }, icon("trash", 16)))];
    });

    const details = h("details", { open: opened.has(hotel.id), ontoggle: (e) => {
      if (e.target.open) opened.add(hotel.id); else opened.delete(hotel.id);
    } },
      h("summary", {}, `Номера: ${rooms[i].length}`), table(["Номер", "Тип", "Цена, ₸", ""], rows), addRoom);

    return h("article", { class: "card admin-hotel" },
      h("div", { class: "admin-hotel-top" },
        h("div", { class: "thumb" }, hotelImage(hotel)),
        h("div", {}, stars(hotel.stars), h("h3", {}, hotel.name),
          h("div", { class: "muted" }, `${cityName(hotel.city)}${hotel.address ? `, ${hotel.address}` : ""}`),
          h("div", { class: "muted small-text" }, hotel.price_from ? `от ${money(hotel.price_from)} за ночь` : "нет номеров")),
        h("div", { class: "row-actions" },
          h("button", { class: "btn secondary small", onclick: () => hotelForm(hotel, rerender) }, icon("edit", 15), "Изменить"),
          h("button", { class: "icon-btn danger", "aria-label": `Удалить отель ${hotel.name}`, onclick: () =>
            remove(`/api/admin/hotels/${hotel.id}`, "Удалить отель?", `«${hotel.name}» и все его номера.`, rerender) }, icon("trash", 16)))),
      details);
  });

  return [
    head("Отели и номера", "Карточки, фотографии, цены",
      h("button", { class: "btn accent", onclick: () => hotelForm(null, rerender) }, icon("plus", 16), "Новый отель")),
    h("div", { class: "stack" }, blocks, !blocks.length && empty("Отелей пока нет")),
  ];
}

/** Search box plus a live-filtered list. */
function filterable(items, text, draw, extra) {
  const box = h("div", {});
  const search = h("input", { type: "search", placeholder: "Поиск", "aria-label": "Поиск" });
  const apply = () => {
    const wanted = search.value.trim().toLowerCase();
    box.replaceChildren(draw(items.filter((x) => text(x).toLowerCase().includes(wanted) && (!extra || extra.match(x)))));
  };
  search.addEventListener("input", apply);
  extra?.node.addEventListener("change", apply);
  apply();
  return [h("div", { class: "toolbar inline" }, search, extra?.node), box];
}

async function bookingsAdmin(rerender) {
  const [bookings, users] = await Promise.all([api("/api/admin/bookings"), api("/auth/users")]);
  const emails = Object.fromEntries(users.map((u) => [u.id, u.email]));
  const guest = (b) => emails[b.user_id] || `id ${b.user_id}`;
  const status = select({ "aria-label": "Статус" }, [["", "Все статусы"], ...Object.entries(STATUSES)]);
  return [head("Брони", `Всего: ${bookings.length}`), filterable(bookings, (b) => `${b.id} ${guest(b)} ${b.hotel}`,
    (list) => table(["№", "Гость", "Отель", "Номер", "Даты", "Сумма", "Статус", ""], list.map((b) => [
      String(b.id), guest(b), b.hotel, b.room_number, `${day(b.check_in)} — ${day(b.check_out)}`, money(b.total), badge(b.status),
      b.status !== "cancelled" ? h("button", { class: "btn secondary small", onclick: () => confirmDialog(
        "Отменить бронь?", `Бронь №${b.id}, ${guest(b)}.`, async () => {
          await api(`/api/bookings/${b.id}`, { method: "DELETE" });
          toast("Бронь отменена");
          rerender();
        }, "Отменить бронь") }, "Отменить") : "",
    ])), { node: status, match: (b) => !status.value || b.status === status.value })];
}

async function reviewsAdmin(rerender) {
  const reviews = await api("/api/admin/reviews");
  return [head("Отзывы", "Оригинал и автоматический перевод"),
    filterable(reviews, (r) => `${r.hotel} ${r.original_text} ${r.translated_text || ""}`, (list) => h("div", { class: "stack" },
      list.map((r) => h("article", { class: "card review" },
        h("div", { class: "between" }, h("div", {}, h("b", {}, r.hotel), " ", stars(r.rating)),
          h("button", { class: "icon-btn danger", "aria-label": "Удалить отзыв", onclick: () =>
            remove(`/api/admin/reviews/${r.id}`, "Удалить отзыв?", r.original_text.slice(0, 140), rerender) }, icon("trash", 16))),
        h("p", {}, r.original_text),
        r.translated_text
          ? r.translated_text !== r.original_text && h("p", { class: "translation" }, `Перевод (${r.source_language}): ${r.translated_text}`)
          : h("span", { class: "badge pending" }, "Перевод готовится"),
        h("span", { class: "muted small-text" }, day(r.created_at)))),
      !list.length && empty("Отзывов нет")))];
}

async function usersAdmin() {
  const users = await api("/auth/users");
  return [head("Пользователи", `Всего: ${users.length}`), filterable(users, (u) => u.email, (list) =>
    table(["ID", "Email", "Роль", "Зарегистрирован"], list.map((u) => [String(u.id), u.email,
      h("span", { class: u.role === "admin" ? "badge confirmed" : "badge" }, u.role === "admin" ? "Администратор" : "Гость"),
      day(u.created_at)])))];
}

const SECTIONS = {
  "": ["Обзор", "chart", overview],
  hotels: ["Отели", "hotel", hotelsAdmin],
  bookings: ["Брони", "ticket", bookingsAdmin],
  reviews: ["Отзывы", "chat", reviewsAdmin],
  users: ["Пользователи", "users", usersAdmin],
};

export async function adminPage(section, rerender) {
  const key = SECTIONS[section] ? section : "";
  const content = await SECTIONS[key][2](rerender);
  return [h("div", { class: "wrap admin" },
    h("aside", { class: "side" }, h("span", { class: "eyebrow dark" }, "Управление"),
      Object.entries(SECTIONS).map(([name, [label, glyph]]) => h("a", {
        href: name ? `#/admin/${name}` : "#/admin", class: name === key ? "active" : null,
      }, icon(glyph), label))),
    h("div", { class: "admin-body" }, content))];
}
