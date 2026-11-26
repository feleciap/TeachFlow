"""Проверка подписи данных, которые Telegram передаёт в Mini App (initData).

Без этой проверки любой человек может прислать чужой telegram_id и войти
под чужим аккаунтом. Подпись делается ботом: Telegram считает HMAC от данных
с ключом, производным от BOT_TOKEN, и кладёт результат в поле ``hash``.
Описание алгоритма: https://core.telegram.org/bots/webapps#validating-data-received-via-the-mini-app
"""

import hashlib
import hmac
import json
import time
from urllib.parse import parse_qsl

MAX_INIT_DATA_LENGTH = 4096
# Допуск на разницу часов между Telegram и сервером.
CLOCK_SKEW_SECONDS = 60


def verify_init_data(
    init_data: str,
    bot_token: str,
    max_age_seconds: int = 86400,
    now: float | None = None,
) -> dict | None:
    """Вернуть данные пользователя Telegram, если подпись верна, иначе None."""
    if not init_data or len(init_data) > MAX_INIT_DATA_LENGTH:
        return None

    try:
        pairs = parse_qsl(init_data, keep_blank_values=True, strict_parsing=True)
    except ValueError:
        return None

    fields = dict(pairs)
    if len(fields) != len(pairs):
        # Повторяющиеся ключи: подпись такого запроса считать не будем.
        return None

    received_hash = fields.pop("hash", None)
    if not received_hash:
        return None

    data_check_string = "\n".join(
        f"{key}={value}" for key, value in sorted(fields.items())
    )

    secret_key = hmac.new(
        b"WebAppData",
        bot_token.encode(),
        hashlib.sha256,
    ).digest()

    expected_hash = hmac.new(
        secret_key,
        data_check_string.encode(),
        hashlib.sha256,
    ).hexdigest()

    if not hmac.compare_digest(expected_hash, received_hash):
        return None

    try:
        auth_date = int(fields["auth_date"])
    except (KeyError, ValueError):
        return None

    current_time = time.time() if now is None else now
    if auth_date > current_time + CLOCK_SKEW_SECONDS:
        return None
    if current_time - auth_date > max_age_seconds:
        return None

    try:
        user = json.loads(fields["user"])
    except (KeyError, ValueError):
        return None

    if not isinstance(user, dict) or not isinstance(user.get("id"), int):
        return None

    return user
