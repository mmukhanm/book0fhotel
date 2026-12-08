# Multi-stage: dependencies are built in the first stage, the runtime stays small.
FROM python:3.12-slim AS build
WORKDIR /build
COPY requirements.txt .
RUN pip install --no-cache-dir --prefix=/install -r requirements.txt

FROM python:3.12-slim
# CA certificate of Yandex Managed Databases (for sslmode=verify-full)
ADD --chmod=644 https://storage.yandexcloud.net/cloud-certs/CA.pem /etc/ssl/yandex-ca.pem
COPY --from=build /install /usr/local
WORKDIR /srv
COPY app ./app
USER 10001
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
