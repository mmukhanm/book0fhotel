// Pages for guests: home, search, hotel, sign-in and "my bookings".
import { diningUrl, hotelImage, picture, roomUrl, sceneUrl } from "./art.js";
import {
  AMENITIES, KINDS, api, badge, cityName, confirmDialog, day, empty, field, h, icon, isoDay, modal,
  money, nights, plural, rating, run, select, session, stars, toast, values,
} from "./ui.js";

const query = (data) => new URLSearchParams(Object.entries(data).filter(([, v]) => v)).toString();

/** Dates from the address bar, falling back to "tomorrow for two nights". */
function readDates(params) {
  let from = params.get("in") || isoDay(1);
  if (from < isoDay(0)) from = isoDay(1);
  let to = params.get("out") || "";
  if (!(to > from)) to = new Date(new Date(from).getTime() + 2 * 864e5).toISOString().slice(0, 10);
  return { from, to };
}

/** Two linked date inputs: check-out is always after check-in. */
function dateInputs(from, to, onchange) {
  const next = (iso) => new Date(new Date(iso).getTime() + 864e5).toISOString().slice(0, 10);
  const checkIn = h("input", { type: "date", value: from, min: isoDay(0), required: true, name: "in" });
  const checkOut = h("input", { type: "date", value: to, min: next(from), required: true, name: "out" });
  checkIn.addEventListener("change", () => {
    if (!checkIn.value) return;
    checkOut.min = next(checkIn.value);
    if (!(checkOut.value > checkIn.value)) checkOut.value = next(checkIn.value);
    onchange?.();
  });
  checkOut.addEventListener("change", () => {
    if (checkOut.value > checkIn.value) onchange?.();
  });
  return [checkIn, checkOut];
}

function searchBar(hotels, params) {
  const { from, to } = readDates(params);
  const [checkIn, checkOut] = dateInputs(from, to);
  const cities = [...new Set(hotels.map((x) => x.city))];
  return h("form", { class: "searchbar", onsubmit: (event) => {
    event.preventDefault();
    location.hash = `#/search?${query(values(event.target))}`;
  } },
    field("Куда", select({ name: "city" },
      [["", "Весь Казахстан"], ...cities.map((c) => [c, cityName(c)])], params.get("city") || "")),
    field("Заезд", checkIn), field("Выезд", checkOut),
    h("button", { class: "btn accent" }, icon("search"), "Найти"));
}

const amenityChips = (list, limit = 99) => h("div", { class: "chips" },
  list.filter((a) => AMENITIES[a]).slice(0, limit).map((a) => h("span", { class: "chip" }, icon(a, 15), AMENITIES[a])));

function hotelCard(hotel, dates) {
  return h("a", { class: "hotel-card", href: `#/hotel/${hotel.id}?${query(dates || {})}` },
    h("div", { class: "thumb" }, hotelImage(hotel)),
    h("div", { class: "hotel-card-body" },
      h("div", { class: "between" }, stars(hotel.stars), rating(hotel.rating, hotel.reviews_count)),
      h("h3", {}, hotel.name),
      h("div", { class: "muted with-icon" }, icon("pin", 15), cityName(hotel.city)),
      amenityChips(hotel.amenities, 3),
      h("div", { class: "between foot" },
        hotel.price_from
          ? h("div", {}, h("span", { class: "price" }, money(hotel.price_from)), h("span", { class: "muted" }, " / ночь"))
          : h("span", { class: "muted" }, "Нет номеров"),
        h("span", { class: "link" }, "Смотреть", icon("arrow", 16)))));
}

const sectionHead = (title, text, link) => h("div", { class: "section-head" },
  h("div", {}, h("h2", {}, title), text && h("p", { class: "muted" }, text)), link);

export async function homePage() {
  const [hotels, reviews] = await Promise.all([api("/api/hotels"), api("/api/reviews/latest")]);
  const cities = [...new Set(hotels.map((x) => x.city))].slice(0, 6);
  const perks = [
    ["bolt", "Подтверждение за секунды", "Бронь обрабатывается автоматически, без звонков и ожидания."],
    ["ticket", "Ваучер в кабинете", "Скачайте подтверждение для заселения в разделе «Мои брони»."],
    ["globe", "Отзывы на понятном языке", "Отзывы иностранных гостей переводятся автоматически."],
    ["check", "Отмена в один клик", "Планы изменились — отмените бронь в личном кабинете."],
  ];
  return [
    h("section", { class: "hero" },
      picture(sceneUrl("Almaty"), "", "hero-art"),
      h("div", { class: "wrap hero-inner" },
        h("span", { class: "eyebrow" }, "Отели по всему Казахстану"),
        h("h1", {}, "Остановитесь там, где начинается путешествие"),
        h("p", {}, "Горы Алматы, берег Каспия, сосны Бурабая — выберите даты и забронируйте номер за минуту."),
        searchBar(hotels, new URLSearchParams()))),
    h("section", { class: "wrap perks" }, perks.map(([name, title, text]) => h("div", { class: "perk" },
      h("span", { class: "perk-icon" }, icon(name, 22)), h("div", {}, h("b", {}, title), h("p", { class: "muted" }, text))))),
    cities.length > 0 && h("section", { class: "wrap section" },
      sectionHead("Популярные направления", "Куда поехать в этот раз"),
      h("div", { class: "cities" }, cities.map((city) => {
        const list = hotels.filter((x) => x.city === city);
        return h("a", { class: "city", href: `#/search?${query({ city })}` },
          picture(sceneUrl(city), cityName(city)),
          h("div", { class: "city-label" }, h("b", {}, cityName(city)),
            h("span", {}, plural(list.length, "отель", "отеля", "отелей"))));
      }))),
    h("section", { class: "wrap section" },
      sectionHead("Отели, которые выбирают", null,
        h("a", { class: "btn secondary", href: "#/search" }, "Все отели", icon("arrow", 16))),
      hotels.length ? h("div", { class: "hotel-grid" }, hotels.slice(0, 6).map((x) => hotelCard(x)))
        : empty("Отелей пока нет", "Администратор ещё не добавил объекты.")),
    reviews.length > 0 && h("section", { class: "wrap section" },
      sectionHead("Что говорят гости"),
      h("div", { class: "quotes" }, reviews.map((r) => h("a", { class: "quote", href: `#/hotel/${r.hotel_id}` },
        stars(r.rating), h("p", {}, r.text),
        h("span", { class: "muted" }, `${r.hotel} · ${cityName(r.city)}`))))),
    h("section", { class: "wrap section" },
      sectionHead("Как это работает"),
      h("ol", { class: "steps" }, [
        ["Выберите отель", "Укажите город и даты — покажем, где есть свободные номера."],
        ["Забронируйте номер", "Проверьте стоимость за все ночи и подтвердите бронь."],
        ["Заселяйтесь с ваучером", "Ваучер появится в кабинете сразу после подтверждения."],
      ].map(([title, text], i) => h("li", {}, h("span", {}, String(i + 1)), h("b", {}, title), h("p", { class: "muted" }, text))))),
  ];
}

export async function searchPage(params) {
  const dates = readDates(params);
  const hotels = await api(`/api/hotels?check_in=${dates.from}&check_out=${dates.to}`);
  const prices = hotels.map((x) => x.price_from).filter(Boolean);
  const top = prices.length ? Math.max(...prices) : 0;
  const filters = { stars: new Set(), amenities: new Set(), price: top, free: true, sort: "recommended" };
  const results = h("div", { class: "results" });
  const count = h("b", {});
  const city = params.get("city") || "";

  function draw() {
    let list = hotels.filter((x) => (!city || x.city === city)
      && (!filters.stars.size || filters.stars.has(x.stars))
      && [...filters.amenities].every((a) => x.amenities.includes(a))
      && (!x.price_from || x.price_from <= filters.price)
      && (!filters.free || x.free_rooms > 0));
    const by = {
      cheap: (a, b) => (a.price_from || Infinity) - (b.price_from || Infinity),
      expensive: (a, b) => (b.price_from || 0) - (a.price_from || 0),
      rating: (a, b) => (b.rating || 0) - (a.rating || 0),
    }[filters.sort];
    if (by) list = [...list].sort(by);
    count.textContent = `Найдено: ${plural(list.length, "отель", "отеля", "отелей")}`;
    results.replaceChildren(...list.map((x) => h("a", {
      class: "result", href: `#/hotel/${x.id}?${query({ in: dates.from, out: dates.to })}`,
    },
      h("div", { class: "thumb" }, hotelImage(x)),
      h("div", { class: "result-body" },
        stars(x.stars), h("h3", {}, x.name),
        h("div", { class: "muted with-icon" }, icon("pin", 15), `${cityName(x.city)}${x.address ? `, ${x.address}` : ""}`),
        h("p", { class: "clamp" }, x.description),
        amenityChips(x.amenities, 4)),
      h("div", { class: "result-side" },
        rating(x.rating, x.reviews_count),
        h("div", {},
          x.price_from && h("div", { class: "price" }, money(x.price_from * nights(dates.from, dates.to))),
          x.price_from && h("div", { class: "muted small-text" },
            `от · ${plural(nights(dates.from, dates.to), "ночь", "ночи", "ночей")}`),
          h("div", { class: x.free_rooms ? "ok-text" : "bad-text" }, x.free_rooms
            ? `Свободно: ${plural(x.free_rooms, "номер", "номера", "номеров")}` : "На эти даты мест нет")),
        h("span", { class: "btn" }, "Выбрать номер")))));
    if (!list.length) {
      results.replaceChildren(empty("Ничего не нашлось", "Измените даты или снимите часть фильтров.",
        h("a", { class: "btn secondary", href: "#/search" }, "Сбросить поиск")));
    }
  }

  const check = (label, set, value) => h("label", { class: "check" }, h("input", { type: "checkbox", onchange: (e) => {
    if (e.target.checked) set.add(value); else set.delete(value);
    draw();
  } }), label);
  const priceLabel = h("span", { class: "muted" }, `до ${money(top)}`);
  const present = Object.keys(AMENITIES).filter((a) => hotels.some((x) => x.amenities.includes(a)));

  const panel = h("details", { class: "filters", open: window.innerWidth > 860 },
    h("summary", {}, "Фильтры"),
    h("label", { class: "check" }, h("input", { type: "checkbox", checked: true, onchange: (e) => {
      filters.free = e.target.checked; draw();
    } }), "Только со свободными номерами"),
    top > 0 && h("fieldset", {}, h("legend", {}, "Цена за ночь"), priceLabel,
      h("input", { type: "range", min: String(Math.min(...prices)), max: String(top), step: "1000", value: String(top),
        "aria-label": "Максимальная цена за ночь", oninput: (e) => {
          // The slider snaps to its step, so the far right position means "no limit".
          const value = Number(e.target.value);
          filters.price = value + 1000 > top ? top : value;
          priceLabel.textContent = `до ${money(filters.price)}`;
          draw();
        } })),
    h("fieldset", {}, h("legend", {}, "Категория"),
      [5, 4, 3, 2, 1].filter((n) => hotels.some((x) => x.stars === n)).map((n) => check(stars(n), filters.stars, n))),
    present.length > 0 && h("fieldset", {}, h("legend", {}, "Удобства"),
      present.map((a) => check(AMENITIES[a], filters.amenities, a))));

  draw();
  return [
    h("section", { class: "band" }, h("div", { class: "wrap" },
      h("h1", {}, city ? `Отели: ${cityName(city)}` : "Все отели Казахстана"),
      searchBar(hotels, params))),
    h("div", { class: "wrap search-layout" }, panel,
      h("div", {},
        h("div", { class: "between toolbar" }, count,
          select({ "aria-label": "Сортировка", onchange: (e) => { filters.sort = e.target.value; draw(); } },
            [["recommended", "Сначала лучшие"], ["cheap", "Сначала дешевле"], ["expensive", "Сначала дороже"],
              ["rating", "По оценке гостей"]])),
        results)),
  ];
}

function reviewsBlock(id, reviews, rerender) {
  const total = reviews.length;
  const average = total ? reviews.reduce((sum, r) => sum + r.rating, 0) / total : 0;
  const summary = total > 0 && h("div", { class: "card review-summary" },
    h("div", { class: "score" }, h("b", {}, average.toFixed(1)), stars(Math.round(average)),
      h("span", { class: "muted" }, plural(total, "отзыв", "отзыва", "отзывов"))),
    h("div", { class: "bars" }, [5, 4, 3, 2, 1].map((n) => {
      const amount = reviews.filter((r) => r.rating === n).length;
      const fill = h("i", {});
      fill.style.width = `${(amount / total) * 100}%`;
      return h("div", { class: "bar" }, h("span", {}, `${n} ★`), h("div", {}, fill), h("span", { class: "muted" }, String(amount)));
    })));

  const form = session.get()
    ? h("form", { class: "card stack", onsubmit: (event) => {
        event.preventDefault();
        const data = values(event.target);
        run(async () => {
          await api(`/api/hotels/${id}/reviews`, { method: "POST", body: { rating: Number(data.rating), text: data.text } });
          toast("Спасибо за отзыв!");
          rerender();
        }, event.submitter);
      } },
      h("h3", {}, "Поделитесь впечатлением"),
      field("Ваша оценка", select({ name: "rating" },
        [[5, "5 — отлично"], [4, "4 — хорошо"], [3, "3 — нормально"], [2, "2 — плохо"], [1, "1 — ужасно"]])),
      field("Отзыв", h("textarea", { name: "text", required: true, minlength: "3", maxlength: "2000", rows: "4",
        placeholder: "Пишите на любом языке — мы переведём" })),
      h("div", {}, h("button", { class: "btn" }, "Отправить отзыв")))
    : h("div", { class: "card muted" }, h("a", { href: `#/login?${query({ next: `#/hotel/${id}` })}`, class: "link" }, "Войдите"),
      ", чтобы оставить отзыв.");

  return [summary, form, reviews.map((r) => {
    const translated = r.translated_text && r.translated_text !== r.original_text;
    return h("article", { class: "card review" },
      h("div", { class: "between" }, stars(r.rating),
        h("span", { class: "muted small-text" }, translated ? `Переведено (${r.source_language})`
          : r.translated_text ? "" : "Перевод готовится")),
      h("p", {}, r.translated_text || r.original_text),
      translated && h("details", {}, h("summary", {}, "Показать оригинал"), h("p", { class: "muted" }, r.original_text)));
  })];
}

export async function hotelPage(id, params, rerender) {
  const [hotel, reviews] = await Promise.all([api(`/api/hotels/${id}`), api(`/api/hotels/${id}/reviews`)]);
  const dates = readDates(params);
  let rooms = [];
  let chosen = null;
  const list = h("div", { class: "stack" });
  const summary = h("div", { class: "summary" });
  const [checkIn, checkOut] = dateInputs(dates.from, dates.to, () => run(loadRooms));

  function book() {
    const room = rooms.find((r) => r.id === chosen);
    if (!room) return;
    if (!session.get()) {
      const next = `#/hotel/${id}?${query({ in: checkIn.value, out: checkOut.value })}`;
      location.hash = `#/login?${query({ next })}`;
      toast("Войдите, чтобы забронировать");
      return;
    }
    const count = nights(checkIn.value, checkOut.value);
    const send = h("button", { class: "btn accent", onclick: () => run(async () => {
      try {
        await api("/api/bookings", { method: "POST",
          body: { room_id: room.id, check_in: checkIn.value, check_out: checkOut.value } });
      } catch (error) {
        close();
        await loadRooms();
        throw error;
      }
      close();
      toast("Бронь создана — подтверждаем");
      location.hash = "#/bookings";
    }, send) }, "Подтвердить бронь");
    const close = modal("Проверьте бронь",
      h("dl", { class: "facts" },
        h("dt", {}, "Отель"), h("dd", {}, `${hotel.name}, ${cityName(hotel.city)}`),
        h("dt", {}, "Номер"), h("dd", {}, `${KINDS[room.kind]?.name || room.kind}, №${room.number}`),
        h("dt", {}, "Даты"), h("dd", {}, `${day(checkIn.value)} — ${day(checkOut.value)}`),
        h("dt", {}, "Расчёт"), h("dd", {}, `${money(room.price_per_night)} × ${plural(count, "ночь", "ночи", "ночей")}`),
        h("dt", {}, "Итого"), h("dd", { class: "price" }, money(room.price_per_night * count))),
      h("p", { class: "muted small-text" }, "Оплата на сайте не требуется. Бронь можно отменить в личном кабинете."),
      h("div", { class: "actions" }, h("button", { class: "btn secondary", onclick: () => close() }, "Назад"), send));
  }

  function drawSummary() {
    const room = rooms.find((r) => r.id === chosen);
    const count = nights(checkIn.value, checkOut.value);
    summary.replaceChildren(...(room ? [
      h("div", { class: "between" }, h("span", {}, `${KINDS[room.kind]?.name || room.kind}, №${room.number}`),
        h("span", { class: "muted" }, `${money(room.price_per_night)} × ${count}`)),
      h("div", { class: "between total" }, h("span", {}, "Итого"), h("span", { class: "price" }, money(room.price_per_night * count))),
      h("button", { class: "btn accent block", onclick: book }, "Забронировать"),
      h("p", { class: "muted small-text center" }, "Без оплаты на сайте"),
    ] : [h("p", { class: "muted" }, rooms.length ? "На эти даты все номера заняты. Попробуйте другие." : "В отеле пока нет номеров.")]));
  }

  function drawRooms() {
    list.replaceChildren(...rooms.map((room) => {
      const kind = KINDS[room.kind] || { name: room.kind, about: "" };
      return h("div", { class: `room${room.id === chosen ? " selected" : ""}${room.available ? "" : " busy"}` },
        picture(roomUrl(room.kind), kind.name),
        h("div", {}, h("h3", {}, `${kind.name} · №${room.number}`), h("p", { class: "muted" }, kind.about),
          h("div", {}, h("span", { class: "price" }, money(room.price_per_night)), h("span", { class: "muted" }, " / ночь"))),
        h("button", { class: room.id === chosen ? "btn" : "btn secondary", disabled: !room.available,
          "aria-pressed": String(room.id === chosen), onclick: () => { chosen = room.id; drawRooms(); } },
          !room.available ? "Занят" : room.id === chosen ? "Выбран" : "Выбрать"));
    }));
    drawSummary();
  }

  async function loadRooms() {
    rooms = await api(`/api/hotels/${id}/rooms?check_in=${checkIn.value}&check_out=${checkOut.value}`);
    if (!rooms.some((r) => r.id === chosen && r.available)) {
      const free = rooms.filter((r) => r.available).sort((a, b) => a.price_per_night - b.price_per_night);
      chosen = free[0]?.id ?? null;
    }
    drawRooms();
  }
  await loadRooms();

  const present = hotel.amenities.filter((a) => AMENITIES[a]);
  return [h("div", { class: "wrap hotel-page" },
    h("nav", { class: "crumbs", "aria-label": "Навигация" }, h("a", { href: "#/" }, "Главная"), "/",
      h("a", { href: `#/search?${query({ city: hotel.city })}` }, cityName(hotel.city)), "/", h("span", {}, hotel.name)),
    h("div", { class: "between title-row" },
      h("div", {}, stars(hotel.stars), h("h1", {}, hotel.name),
        h("div", { class: "muted with-icon" }, icon("pin", 16), `${cityName(hotel.city)}${hotel.address ? `, ${hotel.address}` : ""}`)),
      rating(hotel.rating, hotel.reviews_count)),
    h("div", { class: "gallery" }, hotelImage(hotel), picture(roomUrl("deluxe"), "Номер отеля"), picture(diningUrl(), "Ресторан")),
    h("div", { class: "hotel-layout" },
      h("div", { class: "hotel-main" },
        h("section", {}, h("h2", {}, "Об отеле"), h("p", {}, hotel.description || "Описание пока не добавлено.")),
        present.length > 0 && h("section", {}, h("h2", {}, "Удобства"),
          h("div", { class: "amenities" }, present.map((a) => h("div", {}, icon(a, 20), AMENITIES[a])))),
        h("section", {}, h("h2", {}, "Номера"), list),
        h("section", { class: "stack" }, h("h2", {}, "Отзывы гостей"), reviewsBlock(id, reviews, rerender))),
      h("aside", { class: "booking-box card" }, h("h3", {}, "Ваша бронь"),
        h("div", { class: "date-pair" }, field("Заезд", checkIn), field("Выезд", checkOut)), summary)))];
}

export function loginPage(params) {
  let register = params.get("mode") === "register";
  const title = h("h1", {});
  const hint = h("p", { class: "muted" });
  const password = h("input", { name: "password", type: "password", required: true, minlength: "8" });
  const submit = h("button", { class: "btn accent block" });
  const tabs = ["Вход", "Регистрация"].map((text, i) => h("button", { type: "button", onclick: () => {
    register = i === 1;
    paint();
  } }, text));

  function paint() {
    tabs.forEach((tab, i) => tab.classList.toggle("active", (i === 1) === register));
    title.textContent = register ? "Создайте аккаунт" : "С возвращением";
    hint.textContent = register ? "Пароль — не короче 8 символов." : "Войдите, чтобы управлять бронями.";
    submit.textContent = register ? "Зарегистрироваться" : "Войти";
    password.autocomplete = register ? "new-password" : "current-password";
  }
  paint();

  const form = h("form", { class: "stack", onsubmit: (event) => {
    event.preventDefault();
    const body = values(event.target);
    run(async () => {
      if (register) await api("/auth/register", { method: "POST", body });
      const result = await api("/auth/login", { method: "POST", body });
      session.set({ token: result.access_token, role: result.role, email: body.email });
      const next = params.get("next");
      location.hash = next?.startsWith("#/") ? next : result.role === "admin" ? "#/admin" : "#/";
    }, submit);
  } },
    field("Email", h("input", { name: "email", type: "email", required: true, autocomplete: "username" })),
    field("Пароль", password), submit);

  return [h("div", { class: "wrap auth" },
    h("div", { class: "auth-art" }, picture(sceneUrl("Burabay"), ""),
      h("div", {}, h("b", {}, "Stay.kz"), h("p", {}, "Брони, ваучеры и отзывы — в одном кабинете."))),
    h("div", { class: "auth-form" }, h("div", { class: "tabs" }, tabs), title, hint, form))];
}

const TABS = { upcoming: "Предстоящие", past: "Прошедшие", cancelled: "Отменённые" };
const tabOf = (b) => (b.status === "cancelled" ? "cancelled" : b.check_out <= isoDay(0) ? "past" : "upcoming");

export async function bookingsPage(params, rerender) {
  const [bookings, hotels] = await Promise.all([api("/api/bookings"), api("/api/hotels")]);
  const byId = Object.fromEntries(hotels.map((x) => [x.id, x]));
  const active = TABS[params.get("tab")] ? params.get("tab") : "upcoming";
  const shown = bookings.filter((b) => tabOf(b) === active);

  const cancel = (b) => confirmDialog("Отменить бронь?", `${b.hotel}, ${day(b.check_in)} — ${day(b.check_out)}.`, async () => {
    await api(`/api/bookings/${b.id}`, { method: "DELETE" });
    toast("Бронь отменена");
    rerender();
  }, "Отменить бронь");

  return [h("div", { class: "wrap page" },
    h("h1", {}, "Мои брони"),
    h("div", { class: "tabs" }, Object.entries(TABS).map(([key, text]) => h("a", {
      href: `#/bookings?tab=${key}`, class: key === active ? "active" : null,
    }, `${text} · ${bookings.filter((b) => tabOf(b) === key).length}`))),
    h("div", { class: "stack" }, shown.map((b) => h("article", { class: "trip" },
      h("div", { class: "thumb" }, byId[b.hotel_id] ? hotelImage(byId[b.hotel_id]) : picture(roomUrl(b.room_kind), b.hotel)),
      h("div", { class: "trip-body" },
        h("div", { class: "chips" }, badge(b.status), h("span", { class: "muted small-text" }, `Бронь №${b.id}`)),
        h("h3", {}, h("a", { href: `#/hotel/${b.hotel_id}` }, b.hotel)),
        h("div", { class: "muted" }, `${KINDS[b.room_kind]?.name || b.room_kind}, №${b.room_number}`),
        h("div", { class: "with-icon" }, icon("calendar", 16), `${day(b.check_in)} — ${day(b.check_out)} · ${plural(nights(b.check_in, b.check_out), "ночь", "ночи", "ночей")}`)),
      h("div", { class: "trip-side" },
        h("div", { class: "price" }, money(b.total)),
        b.voucher_url && b.status === "confirmed"
          && h("a", { class: "btn", href: b.voucher_url, target: "_blank", rel: "noopener" }, icon("ticket", 16), "Ваучер"),
        active === "upcoming" && h("button", { class: "btn secondary", onclick: () => cancel(b) }, "Отменить")))),
    !shown.length && empty(active === "upcoming" ? "Пока нет предстоящих поездок" : "Здесь пусто",
      active === "upcoming" ? "Самое время выбрать отель." : null,
      active === "upcoming" && h("a", { class: "btn accent", href: "#/search" }, "Найти отель"))))];
}

/** True while the worker still has something to confirm, so the page should refresh. */
export const hasPending = async () => (await api("/api/bookings")).some((b) => b.status === "pending");
