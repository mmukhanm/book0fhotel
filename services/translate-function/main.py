"""Cloud Function: translate a hotel review uploaded to Object Storage.

Trigger: object created in raw-uploads under reviews/.
Result: saved to PostgreSQL and to the processed-data bucket.
The function authenticates with the IAM token of its own service account.
"""

import json
import logging
import os
import urllib.parse
import urllib.request

log = logging.getLogger()
log.setLevel(logging.INFO)

TRANSLATE_URL = "https://translate.api.cloud.yandex.net/translate/v2/translate"
STORAGE_URL = "https://storage.yandexcloud.net"


def _request(url, token, data=None, method="GET", headers=None):
    request = urllib.request.Request(url, data=data, method=method, headers=headers or {})
    if url.startswith(STORAGE_URL):
        request.add_header("X-YaCloud-SubjectToken", token)
    else:
        request.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(request, timeout=10) as response:
        return response.read()


def object_url(bucket, key):
    return f"{STORAGE_URL}/{bucket}/{urllib.parse.quote(key)}"


def translate(text, target, token):
    body = json.dumps({"targetLanguageCode": target, "texts": [text]}).encode()
    raw = _request(TRANSLATE_URL, token, body, "POST", {"Content-Type": "application/json"})
    result = json.loads(raw)["translations"][0]
    return result["text"], result.get("detectedLanguageCode")


def save_to_db(review_id, translated, language):
    import psycopg  # imported here so unit tests run without a database driver

    with psycopg.connect(
        host=os.environ["DB_HOST"],
        port=6432,
        dbname=os.environ["DB_NAME"],
        user=os.environ["DB_USER"],
        password=os.environ["DB_PASSWORD"],
        sslmode="require",
        connect_timeout=5,
    ) as conn:
        conn.execute(
            "UPDATE reviews SET translated_text = %s, source_language = %s, translated_at = now() "
            "WHERE id = %s",
            (translated, language, review_id),
        )


def handler(event, context):
    token = context.token["access_token"]
    processed = []
    for message in event.get("messages", []):
        details = message["details"]
        bucket, key = details["bucket_id"], details["object_id"]
        try:
            review = json.loads(_request(object_url(bucket, key), token))
            translated, language = translate(review["text"], os.environ["TARGET_LANGUAGE"], token)
            save_to_db(review["review_id"], translated, language)
            _request(
                object_url(os.environ["PROCESSED_BUCKET"], key),
                token,
                json.dumps(
                    {**review, "translated": translated, "language": language}, ensure_ascii=False
                ).encode(),
                "PUT",
                {"Content-Type": "application/json"},
            )
        except Exception:
            log.exception("ERROR translating %s/%s", bucket, key)
            raise  # lets the trigger retry
        log.info("translated review %s from %s", review["review_id"], language)
        processed.append(review["review_id"])
    return {"statusCode": 200, "processed": processed}
