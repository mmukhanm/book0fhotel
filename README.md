# Бронирование отелей — Production-Grade Cloud Infrastructure (тема № 11)

Yandex Cloud (`ru-central1`), Terraform, Managed Kubernetes, Managed PostgreSQL, Object Storage,
Cloud Functions + Translate API, GitHub Actions.

![Архитектура](docs/architecture.png)

## Структура

| Путь | Содержимое |
|---|---|
| `terraform/bootstrap` | бакет для Terraform state |
| `terraform/modules` | vpc, iam, storage, db, k8s, ingress, serverless, monitoring, app |
| `terraform/environments` | `dev` и `prod` |
| `services` | auth-service, core-api-service, worker-service, translate-function |
| `k8s` | манифесты и сбор логов |
| `.github/workflows` | пайплайн CI/CD |
| `scripts` | `tf.ps1`, `build-push.sh`, `deploy.sh` |
| `tests`, `loadtest` | модульные и сквозные тесты, k6 |
| `docs` | записка, презентация, схема, расчёт стоимости |

## Сайт

| Раздел | Что можно делать |
|---|---|
| Гость | поиск по городу и датам с фильтрами, страница отеля, бронь с расчётом стоимости, отмена, ваучер, отзывы |
| Администратор | показатели и графики, редактирование отелей и номеров, цены, все брони, отзывы, пользователи |

Демо-отели добавляются только в пустую базу. Если стенд уже запускался, пересоздайте его командой
`docker compose down -v` (локальные тестовые данные удалятся).

Локально: http://localhost:8000. Тестовый администратор: `admin@hotel.kz`, пароль указан в
`docker-compose.yml`. В облаке пароль генерируется Terraform и лежит в Lockbox (ключ `ADMIN_PASSWORD`).

## Локальный запуск (бесплатно, без облака)

```powershell
docker compose up -d --build --wait
```

```powershell
python tests/e2e.py
```

```powershell
docker compose down -v
```

## Развёртывание в Yandex Cloud

Нужны `yc` (выполнен `yc init`), Terraform, Docker, kubectl и ключ сервисного аккаунта
`sa-terraform` в `%USERPROFILE%\.yc-keys\sa-terraform.json`.

**Ресурсы платные:** dev ≈ 19 ₽/час, prod ≈ 57 ₽/час (`python docs/finops.py`).

1. Один раз создать бакет для state:

   ```powershell
   .\scripts\tf.ps1 bootstrap apply
   ```

2. Развернуть окружение (`dev` или `prod`, но не оба сразу: квота — 2 сети):

   ```powershell
   .\scripts\tf.ps1 dev apply
   ```

3. Собрать и отправить образы (в Git Bash):

   ```bash
   yc container registry configure-docker
   bash scripts/build-push.sh <registry_id из outputs> v1
   ```

4. Задеплоить в кластер:

   ```bash
   LOCKBOX_SECRET_ID=<lockbox_secret_id из outputs> bash scripts/deploy.sh v1 --with-logging
   ```

5. Проверить:

   ```powershell
   python tests/e2e.py https://<IP из outputs>
   ```

6. После работы удалить всё, чтобы не тратить грант:

   ```powershell
   .\scripts\tf.ps1 dev destroy
   ```

## Настройка CI/CD

Репозиторий на GitHub → Settings → Secrets and variables → Actions:

| Тип | Имя | Значение |
|---|---|---|
| secret | `YC_CI_KEY` | JSON-ключ: `yc iam key create --service-account-id <ci_service_account_id> --output ci-key.json` (файл потом удалить) |
| variable | `REGISTRY_ID` | `terraform output registry_id` |
| variable | `LOCKBOX_SECRET_ID` | `terraform output lockbox_secret_id` |
| variable | `FOLDER_ID` | ID каталога |

## Что настраивается вручную

- **Алерты Monitoring** (ресурса в Terraform нет): CPU узла > 80% 3 минуты; ALB 5xx > 1 з/с 2 минуты.
- **Budget Alert** в разделе Billing.
- **Квота дисков** (см. ниже) — заявка в консоли.

## Проверено и не проверено

Проверено: сквозной тест локального стенда, модульные тесты, `terraform validate`,
схема манифестов Kubernetes (kubeconform).

**Ещё не проверено в облаке** — подтвердить при первом развёртывании:

- квота HDD 20 ГБ на зону меньше диска узла 30 ГБ — вероятно, нужна заявка на увеличение;
- выход функции в Translate API и Object Storage при подключении к VPC;
- отправка логов Fluent Bit в Monium и роль `monium.logs.writer`;
- имена метрик на дашборде (`terraform/modules/monitoring`);
- доступность Cloud Functions и Translate для пробного аккаунта.

## Сценарии защиты

```powershell
kubectl -n hotel delete pod -l app=core-api-service --wait=false
```

```powershell
kubectl -n hotel get hpa,pods -w
```

```bash
docker run --rm -i -e BASE_URL=https://<IP> grafana/k6 run - < loadtest/k6.js
```

Переключение мастера БД:

```bash
yc managed-postgresql cluster start-failover <cluster-id>
```

## Использование ИИ

Код и документация подготовлены с помощью Claude (Anthropic, Claude Code); см. декларацию в записке.
