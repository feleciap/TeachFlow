from datetime import datetime, timezone

from app.models.user import User


def utc_now() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def display_name(user: User) -> str:
    full_name = " ".join(part for part in (user.first_name, user.last_name) if part)

    if full_name:
        return full_name

    if user.username:
        return f"@{user.username}"

    return user.email or f"Пользователь {user.id}"


def contact_of(user: User) -> str | None:
    if user.username:
        return f"@{user.username}"

    return user.email
