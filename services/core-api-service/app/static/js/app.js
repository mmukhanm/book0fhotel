// Router: the part after "#" selects the page, its query keeps search terms and dates.
import { adminPage } from "./admin.js";
import { bookingsPage, hasPending, homePage, hotelPage, loginPage, searchPage } from "./guest.js";
import { api, empty, h, icon, session } from "./ui.js";

const app = document.getElementById("app");
const nav = document.getElementById("nav");

function drawNav(path) {
  const current = session.get();
  const link = (href, text, glyph) => h("a", {
    href, class: path === href || (href !== "#/" && path.startsWith(href)) ? "active" : null,
  }, glyph && icon(glyph, 16), text);
  nav.replaceChildren(...[
    link("#/search", "Отели", "hotel"),
    current && link("#/bookings", "Мои брони", "ticket"),
    current?.role === "admin" && link("#/admin", "Админ", "chart"),
    current
      ? h("button", { class: "btn secondary small", title: current.email, onclick: () => {
          session.clear();
          if (location.hash === "#/" || !location.hash) render(); else location.hash = "#/";
        } }, "Выйти")
      : h("a", { class: "btn small", href: "#/login" }, icon("user", 16), "Войти"),
  ].filter(Boolean));
}

let renderId = 0;
let timer;
let lastPath;

async function render() {
  const id = ++renderId;
  clearTimeout(timer);
  const [path, search] = (location.hash || "#/").split("?");
  const params = new URLSearchParams(search);
  const current = session.get();
  const moved = path !== lastPath;
  drawNav(path);
  if (moved) {
    document.querySelectorAll("dialog").forEach((d) => d.close());
    app.replaceChildren(h("div", { class: "wrap loading", "aria-label": "Загрузка" }, h("i", {}), h("i", {}), h("i", {})));
    window.scrollTo(0, 0);
  }
  // Re-renders the current page and keeps the scroll position.
  const rerender = () => render();
  try {
    let content;
    const hotel = path.match(/^#\/hotel\/(\d+)$/);
    if (hotel) content = await hotelPage(hotel[1], params, rerender);
    else if (path === "#/search") content = await searchPage(params);
    else if (path === "#/login") content = loginPage(params);
    else if (path === "#/bookings") content = current ? await bookingsPage(params, rerender) : loginPage(params);
    else if (path === "#/admin" || path.startsWith("#/admin/")) {
      content = current?.role === "admin" ? await adminPage(path.split("/")[2] || "", rerender) : loginPage(params);
    } else content = await homePage();
    if (id !== renderId) return;
    app.replaceChildren(...content.filter(Boolean));
    lastPath = path;
    if (path === "#/bookings" && current) waitForConfirmation(id);
  } catch (error) {
    if (id !== renderId) return;
    lastPath = path;
    app.replaceChildren(h("div", { class: "wrap page" },
      empty("Не получилось загрузить страницу", error.message, h("a", { class: "btn", href: "#/" }, "На главную"))));
  }
}

/** The worker confirms a booking within seconds: refresh once it has. */
function waitForConfirmation(id) {
  hasPending().then((pending) => {
    if (!pending || id !== renderId) return;
    timer = setTimeout(async () => {
      const still = await hasPending().catch(() => true);
      if (id !== renderId) return;
      if (still) waitForConfirmation(id); else render();
    }, 3000);
  }).catch(() => {});
}

window.addEventListener("hashchange", render);
render();
api("/api/version").then((v) => { document.getElementById("version").textContent = `Версия: ${v.version}`; }).catch(() => {});
