"""Builds the 8-slide presentation."""
from pathlib import Path

from finops import hourly, table
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.util import Inches, Pt

HERE = Path(__file__).parent
NAVY, GREY = RGBColor(0x12, 0x2B, 0x4A), RGBColor(0x33, 0x33, 0x33)
prs = Presentation()
prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)


def text(slide, x, y, w, h, lines, size=20, color=GREY, bold=False):
    frame = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h)).text_frame
    frame.word_wrap = True
    for i, line in enumerate(lines):
        par = frame.paragraphs[0] if i == 0 else frame.add_paragraph()
        par.text = line
        par.space_after = Pt(12)
        par.font.size, par.font.color.rgb, par.font.bold = Pt(size), color, bold


def slide(title, lines=None, width=12.0):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    bar = s.shapes.add_shape(1, 0, 0, prs.slide_width, Inches(1.15))
    bar.fill.solid()
    bar.fill.fore_color.rgb = NAVY
    bar.line.fill.background()
    text(s, 0.6, 0.25, 12, 0.8, [title], 30, RGBColor(255, 255, 255), True)
    if lines:
        text(s, 0.7, 1.55, width, 5.5, lines)
    return s


def grid(s, rows, y, widths, size=14):
    shape = s.shapes.add_table(len(rows), len(rows[0]), Inches(0.7), Inches(y),
                               Inches(sum(widths)), Inches(0.35 * len(rows)))
    for j, w in enumerate(widths):
        shape.table.columns[j].width = Inches(w)
    for i, row in enumerate(rows):
        for j, value in enumerate(row):
            cell = shape.table.cell(i, j)
            cell.text = value
            cell.text_frame.paragraphs[0].font.size = Pt(size)


slide("Бронирование отелей: облачная инфраструктура", [
    "Тема № 11 · Yandex Cloud · Terraform, Kubernetes, Serverless, AI",
    "Команда № ___",
    "Cloud Architect & IaC: ___", "Backend & Serverless: ___", "DevOps & SRE: ___"])

s = slide("Архитектура")
s.shapes.add_picture(str(HERE / "architecture.png"), Inches(2.5), Inches(1.3), height=Inches(6.0))

slide("Инфраструктура как код", [
    "Модули: vpc, iam, storage, db, k8s, ingress, serverless, monitoring",
    "Окружения dev (минимальное) и prod (отказоустойчивое)",
    "Remote state в версионируемом бакете Object Storage",
    "Вручную создан только sa-terraform",
    "Учтены квоты аккаунта: 2 vCPU на зону, узлы в зонах a, d, e"])

slide("Сеть и безопасность", [
    "Узлы и БД только в приватных подсетях, выход через NAT-шлюз",
    "Вход только через ALB с TLS-сертификатом из Certificate Manager",
    "Security Groups: интернет → ALB (80/443) → узлы → БД (6432)",
    "Отдельный сервисный аккаунт на каждую подсистему",
    "Секреты в Lockbox, приватные бакеты и presigned URL"])

slide("Приложение и AI", [
    "auth, core-api, worker: Python/FastAPI, взаимодействие по REST",
    "Двойную бронь запрещает сама база (exclusion constraint)",
    "Отзыв → Object Storage → триггер → Cloud Function → Translate API → PostgreSQL",
    "Worker сам подбирает необработанные брони после сбоя"])

slide("CI/CD и отказоустойчивость", [
    "GitHub Actions: Test & Lint → Build & Push → Deploy",
    "Rolling Update без простоя, PodDisruptionBudget",
    "HPA: 2 → 5 подов при CPU > 60%",
    "PostgreSQL: master + replica в разных зонах, резервные копии",
    "Логи: Fluent Bit → Monium; дашборд в Monitoring"])

slide("Результаты тестирования", [
    "Локальный сквозной тест: 9 из 9 проверок пройдены",
    "Нагрузочный тест (k6): RPS ___, p95 ___ мс, подов ___",
    "Удаление пода: восстановление за ___ с",
    "Переключение мастера БД: ___ с, потери данных ___"])

s = slide("Стоимость владения, ₽ в месяц")
grid(s, table(), 1.4, [5.2, 2.2, 2.2, 2.2])
rates = hourly()
text(s, 0.7, 6.4, 12, 0.8, [f"Учебный стенд: dev ≈ {rates['dev']:.0f} ₽/час, "
                            f"prod ≈ {rates['prod']:.0f} ₽/час; после работы — terraform destroy"], 16)

prs.save(HERE / "Презентация.pptx")
