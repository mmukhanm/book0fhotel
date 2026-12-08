// Our own vector illustrations, so the site needs no stock photos or outside services.
// An administrator can replace a hotel's picture with a photo link.
import { h } from "./ui.js";

const url = (body, w = 800, hgt = 500) => "data:image/svg+xml;charset=utf-8," + encodeURIComponent(
  `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${w} ${hgt}" preserveAspectRatio="xMidYMid slice">${body}</svg>`);

const sky = (top, bottom) => `<defs><linearGradient id="s" x1="0" y1="0" x2="0" y2="1">`
  + `<stop offset="0" stop-color="${top}"/><stop offset="1" stop-color="${bottom}"/></linearGradient></defs>`
  + `<rect width="800" height="500" fill="url(#s)"/>`;
const sun = (x, y, r, color) => `<circle cx="${x}" cy="${y}" r="${r * 1.7}" fill="${color}" opacity=".22"/>`
  + `<circle cx="${x}" cy="${y}" r="${r}" fill="${color}"/>`;
const shape = (d, fill) => `<path d="${d}" fill="${fill}"/>`;
const rect = (x, y, w, hgt, fill, rx = 0) => `<rect x="${x}" y="${y}" width="${w}" height="${hgt}" rx="${rx}" fill="${fill}"/>`;
const windows = (x, y, cols, rows, fill) => {
  let out = "";
  for (let c = 0; c < cols; c += 1) {
    for (let r = 0; r < rows; r += 1) out += rect(x + c * 18, y + r * 24, 8, 12, fill, 1);
  }
  return out;
};
const pine = (x, y, size, fill) => shape(
  `M${x} ${y - size * 2.4} l${size * 0.7} ${size} h-${size * 0.35} l${size * 0.65} ${size} h-${size * 0.85}`
  + ` v${size * 0.4} h-${size * 0.3} v-${size * 0.4} h-${size * 0.85} l${size * 0.65} -${size} h-${size * 0.35} Z`, fill);
const waves = (y, fill) => shape(`M0 ${y} q50 -14 100 0 t100 0 t100 0 t100 0 t100 0 t100 0 t100 0 t100 0 V500 H0 Z`, fill);

const SCENES = {
  Almaty: () => sky("#1e3a5f", "#f2b880") + sun(610, 170, 46, "#ffe3b0")
    + shape("M0 330 L150 130 L240 240 L340 90 L480 280 L560 190 L800 350 V500 H0 Z", "#5b7a9d")
    + shape("M150 130 L190 180 L165 175 L145 195 L125 164 Z M340 90 L395 165 L360 155 L335 185 L305 142 Z", "#f5f7fa")
    + shape("M0 390 Q200 290 420 380 T800 350 V500 H0 Z", "#2c5364")
    + [60, 110, 160, 620, 675, 730].map((x, i) => pine(x, 440 + (i % 2) * 14, 30, "#12343b")).join("")
    + rect(260, 340, 280, 110, "#f4ede4", 6) + rect(250, 322, 300, 24, "#0f766e", 6) + windows(284, 362, 14, 3, "#f59e0b"),
  Astana: () => sky("#0b1f44", "#7aa7d9") + sun(150, 110, 34, "#fde7c1")
    + rect(70, 250, 70, 200, "#1d3557") + rect(150, 180, 56, 270, "#27496d") + rect(214, 280, 90, 170, "#1d3557")
    + rect(540, 210, 62, 240, "#27496d") + rect(610, 150, 48, 300, "#1d3557") + rect(668, 260, 82, 190, "#27496d")
    + windows(80, 270, 3, 6, "#ffd27d") + windows(158, 200, 3, 9, "#cfe3ff") + windows(550, 230, 3, 8, "#ffd27d")
    + windows(678, 280, 4, 5, "#cfe3ff")
    + shape("M378 450 L392 190 H408 L422 450 Z", "#e8eef5")
    + `<path d="M392 200 L355 135 M408 200 L445 135 M400 200 V130" stroke="#e8eef5" stroke-width="7" fill="none"/>`
    + `<circle cx="400" cy="130" r="42" fill="#f6b73c"/><circle cx="388" cy="118" r="14" fill="#ffe3a3"/>`
    + waves(440, "#12756f") + waves(468, "#0f5e66"),
  Aktau: () => sky("#2f7fb8", "#ffd9a0") + sun(400, 260, 62, "#fff0c9")
    + shape("M0 270 H800 V500 H0 Z", "#1c7c9c") + waves(320, "#16708f") + waves(370, "#10607f")
    + shape("M0 340 Q160 300 300 390 T520 500 H0 Z", "#e8c890")
    + rect(80, 220, 200, 130, "#fbf7f0", 8) + rect(70, 205, 220, 22, "#c2410c", 6) + windows(100, 245, 10, 3, "#2f7fb8")
    + shape("M600 330 L660 190 L660 330 Z", "#ffffff") + shape("M668 330 L668 215 L715 330 Z", "#f1f5f9")
    + shape("M575 340 H730 L705 366 H605 Z", "#7c2d12"),
  Turkistan: () => sky("#3b2f6b", "#f6a76b") + sun(655, 140, 40, "#ffe0b5")
    + shape("M0 380 Q250 340 450 385 T800 370 V500 H0 Z", "#c98b52")
    + rect(180, 240, 440, 190, "#d9a066") + rect(300, 195, 200, 235, "#e6b47a")
    + shape("M345 430 V310 Q345 250 400 230 Q455 250 455 310 V430 Z", "#7a4a2a")
    + shape("M335 195 C300 120 360 95 400 70 C440 95 500 120 465 195 Z", "#0e8f94") + rect(397, 45, 6, 28, "#f6b73c")
    + shape("M205 240 C185 195 225 175 245 160 C265 175 305 195 285 240 Z", "#13a0a5")
    + shape("M515 240 C495 195 535 175 555 160 C575 175 615 195 595 240 Z", "#13a0a5")
    + windows(205, 280, 5, 4, "#8a5a36") + windows(515, 280, 5, 4, "#8a5a36") + rect(0, 430, 800, 70, "#a96f3d"),
  Burabay: () => sky("#2a5d7c", "#c9e4d6") + sun(180, 120, 38, "#fff3d1")
    + shape("M0 300 Q120 180 230 260 T460 220 Q560 130 640 230 T800 240 V500 H0 Z", "#4f7f72")
    + shape("M0 340 H800 V500 H0 Z", "#2f7f92") + waves(400, "#276d80")
    + [40, 90, 135, 190, 600, 655, 705, 760].map((x, i) => pine(x, 400 + (i % 3) * 18, 34 + (i % 2) * 6, i % 2 ? "#14503f" : "#1b6350")).join("")
    + shape("M300 330 L400 255 L500 330 Z", "#7c3f1d") + rect(318, 325, 164, 85, "#c98f5a")
    + rect(385, 355, 32, 55, "#5b3218", 4) + windows(335, 345, 2, 2, "#ffe29a") + windows(440, 345, 2, 2, "#ffe29a"),
  Shymkent: () => sky("#5ca8c9", "#fde8b5") + sun(640, 120, 48, "#fff1b8")
    + shape("M0 340 Q200 260 420 330 T800 310 V500 H0 Z", "#7fae6a")
    + rect(230, 210, 340, 200, "#fdf6ec", 10) + rect(215, 195, 370, 26, "#b45309", 8) + windows(258, 245, 17, 5, "#4f8fa8")
    + shape("M0 400 H800 V500 H0 Z", "#4d8b52") + rect(250, 420, 300, 55, "#4cc3d9", 26)
    + [90, 150, 660, 720].map((x) => rect(x - 5, 350, 10, 60, "#7c4a21")
      + `<circle cx="${x}" cy="335" r="42" fill="#2f7a4a"/><circle cx="${x - 22}" cy="358" r="24" fill="#3a8c57"/>`
      + `<circle cx="${x + 14}" cy="322" r="6" fill="#f97316"/><circle cx="${x - 14}" cy="345" r="6" fill="#f97316"/>`).join(""),
};
const DEFAULT_SCENE = () => sky("#134e4a", "#99d8cf") + sun(620, 130, 42, "#fef3c7")
  + shape("M0 350 Q200 250 400 340 T800 310 V500 H0 Z", "#0f766e")
  + rect(280, 220, 240, 220, "#f8fafc", 10) + windows(308, 250, 12, 6, "#0f766e") + rect(0, 430, 800, 70, "#115e59");

const WALLS = {
  standard: ["#dbe7e4", "#0f766e"], deluxe: ["#e7ddf0", "#5b4b8a"], suite: ["#f3e3cd", "#9a5b16"],
};
function roomScene(kind) {
  const [wall, accent] = WALLS[kind] || WALLS.standard;
  return rect(0, 0, 800, 500, wall) + rect(0, 380, 800, 120, "#b89a7c")
    + rect(470, 60, 250, 200, "#fff", 8) + rect(484, 74, 222, 172, "#8ec5e8")
    + shape("M484 246 L560 160 L620 215 L660 180 L706 246 Z", "#4f7f72") + sun(660, 112, 18, "#fff3c4")
    + rect(592, 74, 6, 172, "#fff")
    + rect(80, 190, 300, 150, accent, 18) + rect(60, 290, 380, 90, "#fff", 14) + rect(60, 340, 380, 55, accent, 10)
    + rect(105, 262, 100, 48, "#f1f5f9", 14) + rect(225, 262, 100, 48, "#f1f5f9", 14)
    + rect(70, 395, 14, 28, "#5b3a22") + rect(416, 395, 14, 28, "#5b3a22")
    + rect(500, 300, 74, 80, "#7c5a3c", 6) + rect(532, 255, 8, 46, "#475569")
    + shape("M505 262 L520 220 H552 L567 262 Z", "#f6b73c")
    + (kind === "suite" ? rect(610, 320, 150, 70, accent, 16) + rect(610, 290, 36, 100, accent, 14) : "");
}

const diningScene = () => rect(0, 0, 800, 500, "#f7ead9") + rect(0, 360, 800, 140, "#a77b58")
  + [160, 400, 640].map((x) => rect(x - 2, 0, 4, 110, "#475569") + shape(`M${x - 45} 150 Q${x} 80 ${x + 45} 150 Z`, "#0f766e")).join("")
  + rect(130, 300, 540, 26, "#6b4226", 12) + rect(180, 326, 16, 120, "#6b4226") + rect(604, 326, 16, 120, "#6b4226")
  + [230, 400, 570].map((x) => `<ellipse cx="${x}" cy="295" rx="48" ry="10" fill="#fff"/>`
    + `<circle cx="${x}" cy="285" r="14" fill="#f59e0b"/>` + rect(x + 50, 262, 20, 36, "#fff", 4)).join("");

export const sceneUrl = (city) => url((SCENES[city] || DEFAULT_SCENE)());
export const roomUrl = (kind) => url(roomScene(kind));
export const diningUrl = () => url(diningScene());

export function picture(src, alt, cls = "") {
  return h("img", { class: cls, src, alt, loading: "lazy", referrerpolicy: "no-referrer" });
}

/** The hotel's own photo if the administrator set one, otherwise the city illustration. */
export function hotelImage(hotel, cls = "") {
  const node = picture(hotel.image_url || sceneUrl(hotel.city), hotel.name, cls);
  if (hotel.image_url) node.addEventListener("error", () => { node.src = sceneUrl(hotel.city); }, { once: true });
  return node;
}
