"""Проверки подписи initData и хеширования паролей.

Запуск без внешних библиотек, из корня репозитория:
    PYTHONPATH=. python app/test/test_telegram.py
"""

import hashlib
import hmac
import json
import time
from urllib.parse import urlencode

from app.core.passwords import hash_password, verify_password
from app.core.telegram import verify_init_data

BOT_TOKEN = "123456:TEST-TOKEN"


def make_init_data(user: dict, bot_token: str = BOT_TOKEN, auth_date: int | None = None) -> str:
    fields = {
        "auth_date": str(auth_date if auth_date is not None else int(time.time())),
        "query_id": "AAH-test",
        "user": json.dumps(user, separators=(",", ":")),
    }
    data_check_string = "\n".join(f"{k}={v}" for k, v in sorted(fields.items()))
    secret = hmac.new(b"WebAppData", bot_token.encode(), hashlib.sha256).digest()
    fields["hash"] = hmac.new(secret, data_check_string.encode(), hashlib.sha256).hexdigest()
    return urlencode(fields)


def test_valid_signature_returns_user():
    init_data = make_init_data({"id": 42, "first_name": "Аня"})
    user = verify_init_data(init_data, BOT_TOKEN)
    assert user is not None and user["id"] == 42 and user["first_name"] == "Аня"


def test_wrong_bot_token_rejected():
    init_data = make_init_data({"id": 42}, bot_token="999:OTHER")
    assert verify_init_data(init_data, BOT_TOKEN) is None


def test_tampered_user_rejected():
    init_data = make_init_data({"id": 42})
    tampered = init_data.replace("%22id%22%3A42", "%22id%22%3A43")
    assert tampered != init_data
    assert verify_init_data(tampered, BOT_TOKEN) is None


def test_missing_hash_rejected():
    assert verify_init_data("auth_date=1&user=%7B%22id%22%3A1%7D", BOT_TOKEN) is None


def test_old_auth_date_rejected():
    init_data = make_init_data({"id": 42}, auth_date=int(time.time()) - 2 * 86400)
    assert verify_init_data(init_data, BOT_TOKEN, max_age_seconds=86400) is None


def test_future_auth_date_rejected():
    init_data = make_init_data({"id": 42}, auth_date=int(time.time()) + 3600)
    assert verify_init_data(init_data, BOT_TOKEN) is None


def test_garbage_rejected():
    assert verify_init_data("", BOT_TOKEN) is None
    assert verify_init_data("not a query string", BOT_TOKEN) is None
    assert verify_init_data("a=" + "x" * 5000, BOT_TOKEN) is None


def test_password_roundtrip():
    stored = hash_password("correct horse")
    assert verify_password("correct horse", stored)
    assert not verify_password("wrong", stored)
    assert not verify_password("correct horse", "garbage")


if __name__ == "__main__":
    tests = [fn for name, fn in sorted(globals().items()) if name.startswith("test_")]
    for fn in tests:
        fn()
        print("ok", fn.__name__)
    print(f"{len(tests)} passed")
