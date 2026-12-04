import asyncio
import smtplib
from email.message import EmailMessage

from app.core.config import settings
from app.core.logger import logger


def _send_smtp(to: str, subject: str, body: str) -> None:
    message = EmailMessage()
    message["From"] = settings.SMTP_FROM or settings.SMTP_USER
    message["To"] = to
    message["Subject"] = subject
    message.set_content(body)

    if settings.SMTP_SSL:
        server = smtplib.SMTP_SSL(settings.SMTP_HOST, settings.SMTP_PORT, timeout=15)
    else:
        server = smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=15)

    with server:
        if not settings.SMTP_SSL:
            server.starttls()

        if settings.SMTP_USER:
            server.login(settings.SMTP_USER, settings.SMTP_PASSWORD)

        server.send_message(message)


async def send_email(to: str, subject: str, body: str) -> None:
    if settings.EMAIL_BACKEND == "smtp":
        # smtplib блокирующий, поэтому уводим его в отдельный поток.
        await asyncio.to_thread(_send_smtp, to, subject, body)
        return

    # Режим разработки: письмо видно в `docker compose logs app`.
    logger.warning("EMAIL to=%s subject=%s\n%s", to, subject, body)


async def send_code(to: str, code: str, purpose: str) -> None:
    titles = {
        "register": "Подтверждение почты",
        "link": "Подтверждение почты",
        "reset": "Сброс пароля",
    }
    title = titles.get(purpose, "Код подтверждения")

    await send_email(
        to,
        f"{settings.APP_Name}: {title}",
        f"Ваш код: {code}\n\nКод действует 15 минут. Если вы его не запрашивали, просто проигнорируйте письмо.",
    )
