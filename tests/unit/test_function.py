import importlib.util
import json
from pathlib import Path
from types import SimpleNamespace

path = Path(__file__).parents[2] / "services/translate-function/main.py"
spec = importlib.util.spec_from_file_location("translate_main", path)
function = importlib.util.module_from_spec(spec)
spec.loader.exec_module(function)


def test_handler_translates_and_stores(monkeypatch):
    calls, saved = [], []

    def fake_request(url, token, data=None, method="GET", headers=None):
        calls.append((method, url))
        if method == "GET":
            return json.dumps({"review_id": 5, "text": "Great"}).encode()
        if url == function.TRANSLATE_URL:
            return json.dumps(
                {"translations": [{"text": "Отлично", "detectedLanguageCode": "en"}]}
            ).encode()
        return b""

    monkeypatch.setattr(function, "_request", fake_request)
    monkeypatch.setattr(function, "save_to_db", lambda *args: saved.append(args))
    monkeypatch.setenv("TARGET_LANGUAGE", "ru")
    monkeypatch.setenv("PROCESSED_BUCKET", "done")

    event = {"messages": [{"details": {"bucket_id": "raw", "object_id": "reviews/5.json"}}]}
    result = function.handler(event, SimpleNamespace(token={"access_token": "t"}))

    assert result["processed"] == [5]
    assert saved == [(5, "Отлично", "en")]
    assert calls[-1] == ("PUT", f"{function.STORAGE_URL}/done/reviews/5.json")
