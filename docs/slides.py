"""Builds the presentation (14 slides, dark minimal style). All diagrams are editable shapes."""
from pathlib import Path

from finops import TIERS, cost, hourly
from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

HERE = Path(__file__).parent
rgb = RGBColor.from_string
BG, CARD, LINE = rgb("0B0F14"), rgb("131A22"), rgb("2A3642")
TEXT, MUTED, ACCENT = rgb("E8EDF2"), rgb("8B98A5"), rgb("3DDC97")
SANS, MONO = "Calibri", "Consolas"

prs = Presentation()
prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
TITLE_ONLY = prs.slide_layouts[5]


def style(par, size, color=TEXT, bold=False, font=SANS):
    for run in par.runs:
        f = run.font
        f.size, f.bold, f.name = Pt(size), bold, font
        f.color.rgb = color


def text(s, x, y, w, h, value, size=16, color=TEXT, bold=False, font=SANS,
         align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, gap=6):
    box = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    frame = box.text_frame
    frame.word_wrap = True
    frame.margin_left = frame.margin_right = frame.margin_top = frame.margin_bottom = 0
    frame.vertical_anchor = anchor
    for i, line in enumerate([value] if isinstance(value, str) else value):
        par = frame.paragraphs[0] if i == 0 else frame.add_paragraph()
        par.text, par.alignment, par.space_after = line, align, Pt(gap)
        style(par, size, color, bold, font)
    return box


def rect(s, x, y, w, h, fill=CARD, line=None, shape=MSO_SHAPE.RECTANGLE):
    r = s.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    r.shadow.inherit = False
    if fill is None:
        r.fill.background()
    else:
        r.fill.solid()
        r.fill.fore_color.rgb = fill
    if line is None:
        r.line.fill.background()
    else:
        r.line.color.rgb, r.line.width = line, Pt(1)
    return r


def node(s, x, y, w, h, title, sub=None, line=LINE, fill=CARD, size=15):
    rect(s, x, y, w, h, fill, line)
    if sub:
        text(s, x + 0.1, y + h / 2 - 0.34, w - 0.2, 0.3, title, size, bold=True,
             align=PP_ALIGN.CENTER)
        text(s, x + 0.1, y + h / 2 + 0.02, w - 0.2, 0.3, sub, 11, MUTED, font=MONO,
             align=PP_ALIGN.CENTER)
    else:
        text(s, x + 0.1, y, w - 0.2, h, title, size, bold=True, align=PP_ALIGN.CENTER,
             anchor=MSO_ANCHOR.MIDDLE)


def arrow(s, x1, y1, x2, y2, color=MUTED):
    c = s.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2),
                               Inches(y2))
    c.line.color.rgb, c.line.width = color, Pt(1.25)
    ln = c.line._get_or_add_ln()
    tail = ln.makeelement(qn("a:tailEnd"), {"type": "triangle", "w": "med", "len": "med"})
    ln.append(tail)


def slide(title, tag=None, notes=None):
    s = prs.slides.add_slide(TITLE_ONLY)
    s.background.fill.solid()
    s.background.fill.fore_color.rgb = BG
    ph = s.shapes.title
    ph.left, ph.top = Inches(0.7), Inches(0.75)
    ph.width, ph.height = Inches(11.9), Inches(0.7)
    ph.text = title
    ph.text_frame.margin_left = ph.text_frame.margin_right = 0
    ph.text_frame.paragraphs[0].alignment = PP_ALIGN.LEFT
    style(ph.text_frame.paragraphs[0], 34, TEXT, True)
    if tag:
        text(s, 0.7, 0.45, 8, 0.25, tag, 12, ACCENT, font=MONO)
        number = f"{len(prs.slides):02d}"
        text(s, 11.9, 7.0, 0.75, 0.25, number, 11, MUTED, font=MONO, align=PP_ALIGN.RIGHT)
    if notes:
        s.notes_slide.notes_text_frame.text = notes
    return s


def table(s, x, y, widths, rows, size=14, row_h=0.46):
    shape = s.shapes.add_table(len(rows), len(rows[0]), Inches(x), Inches(y),
                               Inches(sum(widths)), Inches(row_h * len(rows)))
    t = shape.table
    t.first_row, t.horz_banding = False, False
    # built-in "No Style, No Grid" table style
    t._tbl.tblPr.find(qn("a:tableStyleId")).text = "{2D5ABB26-0587-4C30-8999-92F81FD0307C}"
    for j, w in enumerate(widths):
        t.columns[j].width = Inches(w)
    for i, row in enumerate(rows):
        for j, value in enumerate(row):
            cell = t.cell(i, j)
            cell.fill.solid()
            cell.fill.fore_color.rgb = CARD if i % 2 else BG
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            cell.text = value
            style(cell.text_frame.paragraphs[0], size, ACCENT if i == 0 else TEXT, i == 0,
                  MONO if i == 0 else SANS)


# 1 ── title
s = slide("Бронирование отелей", notes="Тема № 11. Представить команду и роли.")
s.shapes.title.top, s.shapes.title.height = Inches(2.0), Inches(1.0)
style(s.shapes.title.text_frame.paragraphs[0], 60, TEXT, True)
text(s, 0.7, 1.55, 8, 0.3, "// production-grade cloud infrastructure", 14, ACCENT, font=MONO)
text(s, 0.7, 3.2, 10, 0.5, "Отказоустойчивый сервис в Yandex Cloud, описанный кодом", 22, MUTED)
text(s, 0.7, 4.15, 11, 0.4, "Terraform  ·  Kubernetes  ·  PostgreSQL HA  ·  Serverless  ·  AI",
     16, TEXT, font=MONO)
for i, role in enumerate(["Cloud Architect & IaC", "Backend & Serverless", "DevOps & SRE"]):
    text(s, 0.7 + i * 4.0, 5.9, 3.6, 0.3, role, 12, MUTED, font=MONO)
    text(s, 0.7 + i * 4.0, 6.25, 3.6, 0.4, "Имя Фамилия", 18)
text(s, 10.0, 0.45, 2.65, 0.3, "команда № __", 12, MUTED, font=MONO, align=PP_ALIGN.RIGHT)

# 2 ── task
s = slide("Задача: бронирование без простоев", "// задача")
text(s, 0.7, 1.9, 11.5, 0.9,
     "Гость выбирает номер, бронирует и оставляет отзыв. Отзывы иностранных туристов "
     "переводятся автоматически.", 20, MUTED)
for i, (big, label) in enumerate([("3", "микросервиса\nв Kubernetes"),
                                  ("2", "окружения:\ndev и prod"),
                                  ("8", "модулей\nTerraform"),
                                  ("1", "ресурс создан\nвручную: sa-terraform")]):
    x = 0.7 + i * 3.04
    rect(s, x, 3.3, 2.78, 2.9)
    text(s, x + 0.3, 3.55, 2.2, 1.2, big, 80, ACCENT, True, MONO)
    text(s, x + 0.3, 5.1, 2.3, 0.9, label.split("\n"), 16, gap=0)

# 3 ── architecture
s = slide("Архитектура", "// архитектура", "Путь запроса сверху вниз, событие отзыва справа.")
rect(s, 0.7, 1.75, 8.6, 5.15, None, LINE)
text(s, 0.9, 1.85, 4, 0.25, "VPC", 12, ACCENT, font=MONO)
node(s, 3.35, 2.05, 3.3, 0.8, "Load Balancer", "TLS · public subnet", ACCENT)
rect(s, 0.95, 3.2, 8.1, 3.5, None, LINE)
text(s, 1.15, 6.4, 2.0, 0.25, "private · a/d/e", 11, MUTED, font=MONO)
for x, name, sub in [(1.2, "auth", "JWT"), (3.9, "core-api", "hotels · bookings"),
                     (6.6, "worker", "vouchers")]:
    node(s, x, 3.75, 2.2, 0.95, name, sub)
node(s, 3.2, 5.5, 3.6, 0.95, "PostgreSQL HA", "master + replica", ACCENT)
arrow(s, 4.2, 2.85, 2.5, 3.73)
arrow(s, 5.0, 2.85, 5.0, 3.73)
arrow(s, 3.88, 4.22, 3.43, 4.22)
arrow(s, 6.12, 4.22, 6.57, 4.22)
for x1, x2 in [(2.3, 3.8), (5.0, 5.0), (7.7, 6.2)]:
    arrow(s, x1, 4.72, x2, 5.48)
for y, name, sub in [(2.05, "Object Storage", "raw · processed"),
                     (3.55, "Cloud Function", "trigger on upload"),
                     (5.05, "Translate API", "→ ru")]:
    node(s, 9.9, y, 2.75, 0.95, name, sub)
arrow(s, 11.27, 3.02, 11.27, 3.53, ACCENT)
arrow(s, 11.27, 4.52, 11.27, 5.03, ACCENT)
text(s, 9.9, 6.2, 2.75, 0.7, ["CI/CD · Registry · Lockbox", "Monitoring · Logs"], 12, MUTED,
     font=MONO)

# 4 ── network
s = slide("Наружу открыт только балансировщик", "// сеть")
chain = [("Internet", "0.0.0.0/0"), ("Load Balancer", "sg-alb"), ("K8s nodes", "sg-k8s"),
         ("PostgreSQL", "sg-db")]
for i, (name, sg) in enumerate(chain):
    node(s, 0.7 + i * 3.25, 2.2, 2.2, 1.1, name, sg, ACCENT if i == 1 else LINE)
for i, port in enumerate([":443", ":30080-81", ":6432"]):
    x = 2.9 + i * 3.25
    arrow(s, x + 0.05, 2.75, x + 1.0, 2.75, ACCENT)
    text(s, x, 2.4, 1.05, 0.25, port, 11, ACCENT, font=MONO, align=PP_ALIGN.CENTER)
table(s, 0.7, 4.1, [3.2, 8.75], [
    ["принцип", "реализация"],
    ["Изоляция", "узлы и БД без публичных IP, в приватных подсетях"],
    ["Исходящий трафик", "только через NAT-шлюз"],
    ["Шифрование", "TLS из Certificate Manager (самоподписанный), verify-full к БД"],
    ["API кластера", "открыт для kubectl и CI, доступ по IAM"],
])

# 5 ── IAM
s = slide("Свой аккаунт у каждой подсистемы", "// iam и секреты")
table(s, 0.7, 1.9, [2.7, 6.1], [
    ["service account", "что разрешено"],
    ["sa-terraform", "admin на каталог: создаёт инфраструктуру"],
    ["k8s-cluster", "управление кластером и сетью"],
    ["k8s-nodes", "только скачивать образы"],
    ["core-api / worker", "запись только в свой бакет"],
    ["functions", "Translate, чтение секрета, два бакета"],
    ["trigger", "только вызывать функцию"],
    ["ci", "отправка образов и деплой"],
], 14, 0.52)
for i, (head, body) in enumerate([("Lockbox", "пароли и ключи генерирует Terraform"),
                                  ("K8s Secrets", "создаются при деплое, в Git их нет"),
                                  ("Presigned URL", "файлы приватные, ссылка на 10 минут")]):
    y = 1.9 + i * 1.45
    rect(s, 9.8, y, 2.85, 1.25)
    text(s, 10.0, y + 0.18, 2.5, 0.3, head, 14, ACCENT, True, MONO)
    text(s, 10.0, y + 0.55, 2.5, 0.65, body, 14)

# 6 ── IaC
s = slide("Вся инфраструктура в Terraform", "// infrastructure as code")
for i, (name, what) in enumerate([
        ("vpc", "сеть, NAT, SG"), ("iam", "аккаунты, роли"), ("storage", "бакеты, lifecycle"),
        ("db", "PostgreSQL"), ("k8s", "кластер, registry"), ("ingress", "ALB, TLS"),
        ("serverless", "функция, триггер"), ("monitoring", "дашборд")]):
    x, y = 0.7 + (i % 4) * 3.04, 1.9 + (i // 4) * 1.25
    rect(s, x, y, 2.78, 1.05)
    text(s, x + 0.2, y + 0.18, 2.4, 0.3, f"modules/{name}", 14, ACCENT, font=MONO)
    text(s, x + 0.2, y + 0.6, 2.4, 0.3, what, 14)
table(s, 0.7, 4.75, [3.2, 4.35, 4.4], [
    ["", "dev", "prod"],
    ["Мастер K8s", "зональный", "региональный, 3 зоны"],
    ["Узлы", "1 прерываемый", "3, по одному на зону"],
    ["PostgreSQL", "1 хост", "2 хоста в разных зонах"],
])

# 7 ── services
s = slide("Три сервиса с одной зоной ответственности", "// приложение")
for i, (name, items, api) in enumerate([
        ("auth-service", ["регистрация и вход", "пароли: scrypt", "выпуск и проверка JWT"],
         "POST /auth/login"),
        ("core-api-service", ["отели и номера", "брони и отзывы", "presigned URL"],
         "POST /api/bookings"),
        ("worker-service", ["подтверждает брони", "создаёт ваучеры", "подбирает пропущенное"],
         "internal only")]):
    x = 0.7 + i * 4.05
    rect(s, x, 1.9, 3.8, 3.5)
    text(s, x + 0.3, 2.2, 3.3, 0.35, name, 18, ACCENT, True, MONO)
    text(s, x + 0.3, 2.95, 3.3, 1.7, items, 17, gap=12)
    text(s, x + 0.3, 4.85, 3.3, 0.3, api, 12, MUTED, font=MONO)
text(s, 0.7, 5.85, 11.9, 0.35, "Двойную бронь запрещает сама база данных", 20, bold=True)
text(s, 0.7, 6.3, 11.9, 0.35, "EXCLUDE USING gist (room_id WITH =, daterange(...) WITH &&)", 13,
     MUTED, font=MONO)

# 8 ── AI pipeline
s = slide("Отзыв переводится без участия API", "// serverless + ai")
steps = [("Отзыв", "core-api"), ("Файл", "raw-uploads"), ("Триггер", "on create"),
         ("Функция", "python 3.12"), ("Перевод", "Translate API"), ("Запись", "PostgreSQL")]
for i, (name, sub) in enumerate(steps):
    x = 0.7 + i * 2.05
    text(s, x, 2.35, 1.7, 0.3, f"0{i + 1}", 14, ACCENT, True, MONO, PP_ALIGN.CENTER)
    node(s, x, 2.8, 1.7, 1.2, name, sub, size=17)
    if i < 5:
        arrow(s, x + 1.72, 3.4, x + 2.03, 3.4, ACCENT)
for i, (head, body) in enumerate([
        ("Асинхронно", "гость не ждёт перевод: ответ приходит сразу"),
        ("Повторы", "при ошибке триггер вызывает функцию ещё 3 раза"),
        ("Без ключей", "функция берёт IAM-токен своего сервисного аккаунта")]):
    x = 0.7 + i * 4.05
    text(s, x, 4.9, 3.6, 0.35, head, 20, bold=True)
    text(s, x, 5.4, 3.5, 0.9, body, 15, MUTED)

# 9 ── CI/CD
s = slide("От push до кластера: три стадии", "// ci/cd")
for i, (name, items) in enumerate([
        ("Test & Lint", ["ruff и pytest", "сквозной тест в compose", "terraform validate"]),
        ("Build & Push", ["multi-stage Dockerfile", "тег = SHA коммита",
                          "Yandex Container Registry"]),
        ("Deploy", ["Rolling Update", "maxUnavailable: 0", "ожидание rollout status"])]):
    x = 0.7 + i * 4.15
    rect(s, x, 2.1, 3.65, 3.3, CARD, ACCENT if i == 0 else LINE)
    text(s, x + 0.3, 2.4, 3.1, 0.4, name, 22, bold=True)
    text(s, x + 0.3, 3.25, 3.2, 1.9, items, 15, MUTED, gap=14)
    if i < 2:
        arrow(s, x + 3.68, 3.75, x + 4.12, 3.75, ACCENT)
text(s, 0.7, 5.9, 11.9, 0.8,
     ["✓  Test & Lint проходит в GitHub Actions",
      "○  Build и Deploy включаются после развёртывания стенда"], 15, MUTED, font=MONO)

# 10 ── resilience
s = slide("Сбой одного компонента не критичен", "// отказоустойчивость")
text(s, 0.7, 1.9, 5, 1.3, "2 → 5", 88, ACCENT, True, MONO)
text(s, 0.7, 3.35, 4.6, 0.9, "подов auth и core-api при загрузке CPU выше 60% (HPA)", 18)
table(s, 5.9, 2.0, [2.55, 4.2], [
    ["сбой", "реакция системы"],
    ["Удалён под", "Deployment создаёт новый"],
    ["Под не готов", "readiness убирает из трафика"],
    ["Упал мастер БД", "реплика становится мастером"],
    ["Потерян вызов", "worker находит бронь в БД"],
    ["Выкатка версии", "старые поды ждут новые"],
], 15, 0.55)
text(s, 0.7, 5.9, 11.9, 0.8, ["$ kubectl -n hotel delete pod <name>",
                              "$ k6 run loadtest/k6.js"], 15, MUTED, font=MONO)

# 11 ── observability
s = slide("Что мы видим в эксплуатации", "// observability")
for i, (head, items) in enumerate([
        ("Метрики", ["CPU и RAM узлов", "RPS и HTTP 5xx", "метрики PostgreSQL"]),
        ("Алерты", ["CPU узла > 80% за 3 мин", "5xx > 1 з/с за 2 мин", "Budget Alert"]),
        ("Логи", ["Fluent Bit на узлах", "Monium вместо Cloud Logging", "фильтр level = ERROR"])]):
    x = 0.7 + i * 4.05
    rect(s, x, 1.95, 3.8, 3.2)
    text(s, x + 0.3, 2.25, 3.2, 0.4, head, 22, ACCENT, True)
    text(s, x + 0.3, 3.1, 3.3, 1.8, items, 16, gap=14)
text(s, 0.7, 5.7, 11.9, 0.8,
     "Cloud Logging закрыт для новых клиентов с 22.10.2026, поэтому логи идут в Monium.", 16, MUTED)

# 12 ── FinOps
s = slide("Стоимость растёт медленнее аудитории", "// finops")
totals = {n: sum(cost(int(n.replace(" ", "")), t).values()) for n, t in TIERS.items()}
data = CategoryChartData()
data.categories = [f"{n} пользователей" for n in totals]
data.add_series("тыс. ₽ в месяц", [round(v / 1000, 1) for v in totals.values()])
chart = s.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, Inches(0.7), Inches(1.8), Inches(7.6),
                           Inches(4.6), data).chart
chart.has_legend = False
chart.has_title = False
chart.font.size, chart.font.color.rgb, chart.font.name = Pt(13), MUTED, SANS
chart.value_axis.visible = False
chart.value_axis.has_major_gridlines = False
chart.category_axis.format.line.color.rgb = LINE
plot = chart.plots[0]
plot.gap_width, plot.has_data_labels = 60, True
labels = plot.data_labels
labels.number_format, labels.number_format_is_linked = '0" тыс. ₽"', False
labels.position = XL_LABEL_POSITION.OUTSIDE_END
labels.font.size, labels.font.color.rgb = Pt(16), TEXT
plot.series[0].format.fill.solid()
plot.series[0].format.fill.fore_color.rgb = ACCENT
text(s, 9.0, 1.95, 3.6, 0.3, "на пользователя в месяц", 12, MUTED, font=MONO)
for i, (n, v) in enumerate(totals.items()):
    y = 2.45 + i * 0.85
    text(s, 9.0, y, 1.9, 0.6, f"{v / int(n.replace(' ', '')):.0f} ₽", 32, ACCENT, True, MONO)
    text(s, 11.0, y + 0.17, 1.65, 0.3, f"при {n}", 14, MUTED)
rates = hourly()
text(s, 9.0, 5.3, 3.65, 1.0, [f"dev   ≈ {rates['dev']:.0f} ₽/час",
                              f"prod  ≈ {rates['prod']:.0f} ₽/час",
                              "вне работы: destroy"], 14, TEXT, font=MONO)
text(s, 0.7, 6.6, 10.5, 0.3, "Цены: биллинговый API Yandex Cloud, 08.12.2026; расчёт docs/finops.py",
     11, MUTED, font=MONO)

# 13 ── verification
s = slide("Что проверено и что покажем вживую", "// тестирование",
          "Перед защитой вписать измеренные значения. Не заполнять без замеров.")
table(s, 0.7, 1.9, [5.6, 3.1, 3.25], [
    ["проверка", "локально", "в облаке"],
    ["Сквозной сценарий бронирования", "9 / 9", "—"],
    ["Модульные тесты", "3 / 3", "—"],
    ["Перевод отзыва функцией", "unit-тест", "—"],
    ["Нагрузка: RPS / p95 / число подов", "—", "—"],
    ["Удаление пода: время восстановления", "—", "—"],
    ["Failover БД: время переключения", "—", "—"],
], 16, 0.6)
text(s, 0.7, 6.4, 11.9, 0.35, "Прочерк: измерение ещё не проводилось", 14, MUTED, font=MONO)

# 14 ── end
s = slide("Вопросы?", notes="Перейти к live demo.")
s.shapes.title.top, s.shapes.title.height = Inches(2.5), Inches(1.0)
style(s.shapes.title.text_frame.paragraphs[0], 60, TEXT, True)
text(s, 0.7, 2.05, 8, 0.3, "// live demo", 14, ACCENT, font=MONO)
text(s, 0.7, 3.9, 11, 0.4, "github.com/mmukhanm/book0fhotel", 22, ACCENT, font=MONO)
text(s, 0.7, 5.9, 11.9, 0.8,
     "При подготовке проекта использовался ИИ-ассистент Claude (Anthropic); подробности в "
     "пояснительной записке.", 13, MUTED)

prs.save(HERE / "Презентация.pptx")
