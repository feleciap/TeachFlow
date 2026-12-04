"""Коды подтверждения из письма. Пока код не введён, ничего не пишется в базу данных:
данные ожидающей регистрации лежат в Redis и сами удаляются по истечении срока.
"""

import hashlib
import hmac
import json
import secrets

REGISTER_TTL_SECONDS = 30 * 60
CODE_TTL_SECONDS = 15 * 60
MAX_ATTEMPTS = 5
RESEND_COOLDOWN_SECONDS = 60
HOURLY_LIMIT = 5


class CodeCooldown(Exception):
    """Код уже отправляли меньше минуты назад."""


class TooManyCodes(Exception):
    """Слишком много кодов за час."""


class VerificationService:
    """Работает с любым объектом, похожим на redis.asyncio.Redis (get, set, delete, incr, expire, ttl)."""

    def __init__(self, redis_client, secret: str):
        self.redis = redis_client
        self.secret = secret

    @staticmethod
    def generate_code() -> str:
        return f"{secrets.randbelow(10**6):06d}"

    def _hash(self, purpose: str, subject: str, code: str) -> str:
        message = f"{purpose}:{subject}:{code}".encode()

        return hmac.new(self.secret.encode(), message, hashlib.sha256).hexdigest()

    @staticmethod
    def _key(purpose: str, subject: str) -> str:
        return f"verify:{purpose}:{subject}"

    async def start(
        self,
        purpose: str,
        subject: str,
        payload: dict,
        ttl: int = CODE_TTL_SECONDS,
    ) -> str:
        """Создать код и вернуть его (отправка письма вне этого класса)."""
        # Не чаще раза в минуту на один адрес.
        cooldown_set = await self.redis.set(
            f"verify_cd:{purpose}:{subject}",
            "1",
            ex=RESEND_COOLDOWN_SECONDS,
            nx=True,
        )

        if not cooldown_set:
            raise CodeCooldown

        hourly_key = f"verify_hr:{purpose}:{subject}"
        sent = await self.redis.incr(hourly_key)

        if sent == 1:
            await self.redis.expire(hourly_key, 3600)

        if sent > HOURLY_LIMIT:
            raise TooManyCodes

        code = self.generate_code()

        record = {
            "code_hash": self._hash(purpose, subject, code),
            "attempts": 0,
            "payload": payload,
        }

        await self.redis.set(self._key(purpose, subject), json.dumps(record), ex=ttl)

        return code

    async def resend(self, purpose: str, subject: str) -> str | None:
        """Новый код для уже начатой операции (данные берутся из прежней записи).
        None: операции нет или она истекла, нужно начать заново."""
        raw = await self.redis.get(self._key(purpose, subject))

        if raw is None:
            return None

        return await self.start(purpose, subject, json.loads(raw)["payload"])

    async def verify(self, purpose: str, subject: str, code: str) -> dict | None:
        """Вернуть сохранённые данные, если код верный. Иначе None."""
        key = self._key(purpose, subject)
        raw = await self.redis.get(key)

        if raw is None:
            return None

        record = json.loads(raw)

        if hmac.compare_digest(record["code_hash"], self._hash(purpose, subject, code.strip())):
            await self.redis.delete(key)

            return record["payload"]

        record["attempts"] += 1

        if record["attempts"] >= MAX_ATTEMPTS:
            await self.redis.delete(key)
        else:
            remaining = await self.redis.ttl(key)
            await self.redis.set(key, json.dumps(record), ex=max(int(remaining), 1))

        return None
