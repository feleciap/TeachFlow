def is_owner(
    email: str | None,
    telegram_id: int | None,
    owner_email: str,
    owner_telegram_id: int,
) -> bool:
    """Владелец установки: тот, чья проверенная почта или Telegram-аккаунт указаны в .env.

    Сюда попадают только подтверждённые данные (код из письма или подпись Telegram),
    поэтому чужим адресом владельцем не стать.
    """
    normalized_owner_email = owner_email.strip().lower()

    if normalized_owner_email and email and email.strip().lower() == normalized_owner_email:
        return True

    return bool(owner_telegram_id) and telegram_id == owner_telegram_id
