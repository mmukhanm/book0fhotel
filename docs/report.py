"""Builds the explanatory note (docx). Fill in the yellow placeholders before submitting."""
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK, WD_COLOR_INDEX
from docx.shared import Cm, Pt
from finops import hourly, table

HERE = Path(__file__).parent
doc = Document()
for s in doc.sections:
    s.page_height, s.page_width = Cm(29.7), Cm(21)
    s.left_margin, s.right_margin = Cm(3), Cm(1.5)
    s.top_margin = s.bottom_margin = Cm(2)
normal = doc.styles["Normal"]
normal.font.name, normal.font.size = "Times New Roman", Pt(12)
normal.paragraph_format.line_spacing = 1.15


def h(text, level=1):
    doc.add_heading(text, level)


def p(text):
    doc.add_paragraph(text)


def bullets(*items):
    for item in items:
        doc.add_paragraph(item, style="List Bullet")


def todo(text):
    run = doc.add_paragraph().add_run(f"[ЗАПОЛНИТЬ: {text}]")
    run.font.highlight_color = WD_COLOR_INDEX.YELLOW


def grid(rows, widths=None):
    t = doc.add_table(rows=len(rows), cols=len(rows[0]))
    t.style = "Light Grid Accent 1"
    for i, row in enumerate(rows):
        for j, value in enumerate(row):
            cell = t.cell(i, j)
            cell.text = str(value)
            cell.paragraphs[0].runs[0].font.size = Pt(10)
            if widths:
                cell.width = Cm(widths[j])
    doc.add_paragraph()


def page():
    doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)


def center(text, size=14, bold=False):
    par = doc.add_paragraph()
    par.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = par.add_run(text)
    run.font.size, run.bold = Pt(size), bold


# ---------- title ----------
center("Алматы Менеджмент Университет (AlmaU)")
for _ in range(5):
    doc.add_paragraph()
center("ПОЯСНИТЕЛЬНАЯ ЗАПИСКА", 18, True)
center("Итоговый проект «Production-Grade Cloud Infrastructure»")
center("Тема № 11: Бронирование отелей", 16, True)
doc.add_paragraph()
todo("проверить название университета, дисциплину, преподавателя")
todo("номер команды")
grid([["Роль", "ФИО участника"],
      ["Cloud Architect & IaC Engineer", ""],
      ["Backend & Serverless Developer", ""],
      ["DevOps & SRE Engineer", ""]], [8, 8])
for _ in range(6):
    doc.add_paragraph()
center("Алматы, 2026")
page()

h("1. Постановка задачи и предметная область")
p("Сервис бронирования отелей: гость регистрируется, выбирает отель и номер, создаёт бронь, "
  "получает ваучер и оставляет отзыв. Отзывы иностранных гостей автоматически переводятся на "
  "русский язык через Yandex Translate API. Инфраструктура развёрнута в Yandex Cloud, регион "
  "ru-central1, и полностью описана кодом Terraform.")
p("Регион Казахстан рассматривался и отклонён: в нём недоступны Cloud Functions и Translate API, "
  "обязательные по заданию.")
h("Сущности базы данных", 2)
grid([["Таблица", "Назначение", "Ключевые ограничения"],
      ["users", "учётные записи гостей", "уникальный email, пароль хранится как scrypt-хеш"],
      ["hotels, rooms", "отели и номера", "уникальный номер комнаты в отеле, цена > 0"],
      ["bookings", "брони", "EXCLUDE USING gist: пересекающиеся брони одной комнаты запрещены"],
      ["reviews", "отзывы и переводы", "рейтинг 1–5, translated_text заполняет функция"]],
     [3, 4.5, 9])

h("2. Архитектура решения")
doc.add_picture(str(HERE / "architecture.png"), width=Cm(16.5))
p("Рисунок 1. Архитектурная схема (редактируемый файл: docs/architecture.drawio).")
h("Микросервисы", 2)
grid([["Сервис", "Функции", "Доступ"],
      ["auth-service", "регистрация, вход, выпуск и проверка JWT", "через ALB, путь /auth"],
      ["core-api-service", "отели, номера, брони, отзывы, presigned URL", "через ALB, путь /"],
      ["worker-service", "подтверждение броней, генерация ваучеров", "только внутри кластера"]],
     [4, 8, 4.5])
p("Взаимодействие по REST: core-api проверяет токен в auth-service и передаёт новую бронь в "
  "worker-service с внутренним токеном. Если вызов потерян (например, под удалён), worker раз в "
  "30 секунд сам находит неподтверждённые брони в базе. Состояние хранится только в PostgreSQL "
  "и Object Storage, поэтому удаление любого пода не приводит к потере данных.")
h("Событийная обработка отзывов", 2)
p("1) core-api сохраняет отзыв в БД и кладёт JSON-файл в бакет raw-uploads с префиксом reviews/. "
  "2) Триггер Object Storage запускает функцию translate-review. 3) Функция вызывает Translate API "
  "с IAM-токеном своего сервисного аккаунта. 4) Перевод и язык оригинала записываются в таблицу "
  "reviews, копия результата — в бакет processed-data. При ошибке триггер повторяет вызов 3 раза.")

h("3. Infrastructure as Code")
grid([["Каталог", "Содержимое"],
      ["modules/vpc", "сеть, подсети, NAT-шлюз, таблица маршрутов, группы безопасности"],
      ["modules/iam", "сервисные аккаунты и их роли"],
      ["modules/storage", "бакеты, lifecycle, права на бакеты, статические ключи"],
      ["modules/db", "кластер PostgreSQL, пользователь, база"],
      ["modules/k8s", "кластер, группа узлов, Container Registry"],
      ["modules/ingress", "ALB, роутер, backend-группы, сертификат"],
      ["modules/serverless", "функция и триггер"],
      ["modules/monitoring", "дашборд"],
      ["modules/app", "сборка всего стенда из модулей"],
      ["environments/dev, prod", "параметры окружений и remote state"]], [5, 11.5])
grid([["Параметр", "dev", "prod"],
      ["Мастер Kubernetes", "зональный", "региональный (3 зоны)"],
      ["Узлы", "1, прерываемый, 50% vCPU", "3, по одному в зонах a, d, e"],
      ["PostgreSQL", "1 хост, b2.medium", "2 хоста (a, d), c3-c2-m4"]], [5, 5.5, 6])
p("Terraform state хранится в версионируемом бакете Object Storage. Бакет создаётся отдельной "
  "конфигурацией terraform/bootstrap. Вручную создан только сервисный аккаунт sa-terraform, что "
  "разрешено заданием.")
h("Ограничения учебного аккаунта и принятые решения", 2)
bullets("Квота 2 vCPU на зону: узлы распределены по трём зонам, обновление идёт без добавочного узла.",
        "Квота 2 сети: окружения dev и prod разворачиваются по очереди.",
        "В зоне ru-central1-b нет квоты на vCPU: используются зоны a, d, e.",
        "Нет доменного имени: самоподписанный сертификат импортирован в Certificate Manager.")

h("4. Сетевая политика и безопасность")
grid([["Подсеть", "CIDR", "Зона", "Публичные IP"],
      ["public", "10.10.0.0/24", "a", "только балансировщик"],
      ["private-a", "10.10.1.0/24", "a", "нет"],
      ["private-d", "10.10.2.0/24", "d", "нет"],
      ["private-e", "10.10.3.0/24", "e", "нет"]], [4, 4, 2, 5])
p("Узлы Kubernetes и хосты БД не имеют публичных адресов; исходящий трафик идёт через NAT-шлюз. "
  "Единственная точка входа приложения — Application Load Balancer, HTTP перенаправляется на HTTPS.")
grid([["Группа", "Входящие правила", "Обоснование"],
      ["sg-alb", "80, 443 из интернета; 30080 от health check Yandex", "только веб-трафик"],
      ["sg-k8s", "30080, 30081 от sg-alb; трафик внутри кластера", "узлы не доступны извне"],
      ["sg-k8s-api", "443, 6443 из интернета (только мастер)", "kubectl и CI; нужна авторизация IAM"],
      ["sg-db", "6432 из приватных подсетей и 198.19.0.0/16", "приложения и Cloud Functions"]],
     [3, 8, 5.5])
p("Managed PostgreSQL принимает подключения на порту 6432 (пулер), поэтому открыт он, а не 5432. "
  "Соединения приложений шифруются с проверкой сертификата (sslmode=verify-full).")
h("IAM: принцип наименьших привилегий", 2)
grid([["Сервисный аккаунт", "Роли"],
      ["sa-terraform", "admin на каталог (создаёт ресурсы и назначает роли)"],
      ["sa-…-k8s-cluster", "k8s.clusters.agent, vpc.publicAdmin, load-balancer.admin"],
      ["sa-…-k8s-nodes", "container-registry.images.puller"],
      ["sa-…-functions", "ai.translate.user; чтение raw, запись processed; чтение секрета"],
      ["sa-…-trigger", "functions.functionInvoker"],
      ["sa-…-core-api", "storage.uploader на бакет raw-uploads"],
      ["sa-…-worker", "storage.uploader на бакет processed-data"],
      ["sa-…-logging", "monium.logs.writer"],
      ["sa-…-ci", "images.pusher, k8s.viewer, k8s.cluster-api.editor, lockbox.payloadViewer"]],
     [5, 11.5])
p("Пароли и ключи генерируются Terraform и хранятся в Yandex Lockbox. При деплое из них создаются "
  "Kubernetes Secrets. В репозитории секретов нет. Бакеты приватные, файлы выдаются по presigned "
  "URL со сроком действия 10 минут.")

h("5. Kubernetes и CI/CD")
bullets("Multi-stage Dockerfile, запуск от непривилегированного пользователя.",
        "Deployment с requests 100m/128Mi и limits 500m/256Mi, startup, liveness и readiness probes.",
        "HPA для auth и core-api: от 2 до 5 подов при загрузке CPU выше 60%.",
        "RollingUpdate с maxUnavailable: 0 и PodDisruptionBudget — обновление без простоя.",
        "ConfigMap для настроек, Secret для паролей.")
grid([["Стадия GitHub Actions", "Действия"],
      ["test-and-lint", "ruff, pytest, сквозной тест в docker compose, terraform fmt/validate"],
      ["build-and-push", "сборка образов с тегом коммита, отправка в Container Registry"],
      ["deploy", "обновление манифестов и ожидание rollout status"]], [5, 11.5])

h("6. Наблюдаемость")
p("Дашборд Yandex Monitoring создаётся Terraform и содержит CPU и память узлов, RPS и ошибки 5xx "
  "балансировщика, метрики PostgreSQL. Логи подов собирает Fluent Bit и отправляет в Monium: "
  "подключение Cloud Logging для новых клиентов прекращено с 22 октября 2026 года.")
p("Правила оповещений (в провайдере Terraform ресурса нет, настраиваются в консоли):")
grid([["Алерт", "Условие"],
      ["CPU узла", "> 80% в течение 3 минут"],
      ["Ошибки HTTP 5xx", "> 1 запроса в секунду в течение 2 минут"]], [6, 10.5])
todo("скриншот дашборда")
todo("скриншот сработавшего алерта")
todo("скриншот логов с фильтром level = ERROR")

h("7. Проверка работы")
p("Локально пройден сквозной тест tests/e2e.py (PostgreSQL и эмулятор S3): регистрация, вход, "
  "список отелей, отказ без токена, создание брони, запрет двойной брони, подтверждение брони "
  "worker-сервисом, presigned URL ваучера, приём отзыва. Все 9 проверок успешны. Модульные тесты "
  "аутентификации и функции перевода также пройдены.")
grid([["Сценарий защиты", "Команда", "Ожидаемый результат"],
      ["Failover пода", "kubectl -n hotel delete pod <имя>", "новый под, запросы не прерываются"],
      ["Failover БД", "смена мастера кластера", "реплика становится мастером, данные целы"],
      ["Нагрузка", "k6 run loadtest/k6.js", "HPA увеличивает число подов"],
      ["IaC", "scripts/tf.ps1 prod plan", "изменения видны в плане"]], [4, 5.5, 7])
todo("результаты нагрузочного теста в облаке: RPS, p95, число подов, скриншоты")
todo("результаты failover-тестов: время восстановления")

h("8. FinOps")
p("Цены получены из биллингового API Yandex Cloud 08.12.2026 (RUB), расчёт воспроизводится "
  "скриптом docs/finops.py. Месяц — 720 часов.")
grid(table(), [6.5, 3.3, 3.3, 3.3])
p("Допущения: на пользователя в месяц 2 отзыва по 300 символов и 5 МБ файлов; диск узла 30 ГБ; "
  "100 пользователей — зональный мастер и 2 узла с 50% vCPU; 1 000 — региональный мастер и 3 узла; "
  "10 000 — мастер 4 vCPU, 6 узлов по 4 vCPU, БД 4 vCPU / 8 ГБ, ALB 6 ресурсных единиц.")
rates = hourly()
p(f"Основная статья расходов — постоянно включённые ресурсы. Стенд dev стоит около "
  f"{rates['dev']:.0f} ₽/час, prod — около {rates['prod']:.0f} ₽/час, поэтому после работы стенд "
  "удаляется командой terraform destroy.")
p("Способы экономии: прерываемые узлы в dev, зональный мастер для малой нагрузки, холодное "
  "хранилище для файлов старше 30 дней, удаление временных файлов через 7 дней.")
todo("расчёт тех же конфигураций в калькуляторе Yandex Cloud и скриншоты")
todo("скриншот настроенного Budget Alert")

h("9. Декларация об использовании ИИ")
p("Согласно правилам академической честности (ПМУА 007-26):")
grid([["Инструмент", "Цель", "Этапы применения"],
      ["Claude (Anthropic), Claude Code",
       "генерация кода и документации, проверка решений",
       "Terraform-модули, микросервисы, функция перевода, Dockerfile, манифесты Kubernetes, "
       "CI/CD, тесты, схема, расчёт FinOps, черновики записки и презентации"]], [3.5, 4, 9])
todo("что участники команды проверили, изменили и настроили самостоятельно")

h("10. Выводы")
todo("выводы команды после развёртывания и тестов")

doc.save(HERE / "Пояснительная_записка.docx")
