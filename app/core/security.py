from datetime import datetime, timedelta, UTC
from uuid import uuid4

from jose import jwt, JWTError

from app.core.config import settings


def create_access_token(data: dict) -> str:
    to_encode = data.copy()

    expire = datetime.now(UTC) + timedelta(
        minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES
    )

    to_encode.update({
        "exp": expire,
        "type": "access",
        "jti": str(uuid4()),
    })

    return jwt.encode(
        to_encode,
        settings.SECRET_KEY,
        algorithm=settings.ALGORITHM,
    )


def create_refresh_token(data: dict) -> str:
    to_encode = data.copy()

    expire = datetime.now(UTC) + timedelta(
        days=settings.REFRESH_TOKEN_EXPIRE_DAYS
    )

    to_encode.update({
        "exp": expire,
        "type": "refresh",
        "jti": str(uuid4()),
    })

    return jwt.encode(
        to_encode,
        settings.SECRET_KEY,
        algorithm=settings.ALGORITHM,
    )


def decode_token(token: str) -> dict | None:
    try:
        return jwt.decode(
            token,
            settings.SECRET_KEY,
            algorithms=[settings.ALGORITHM],
        )
    except JWTError:
        return None


def decode_access_token(token: str) -> dict | None:
    payload = decode_token(token)

    if not payload or payload.get("type") != "access":
        return None

    return payload


def decode_refresh_token(token: str) -> dict | None:
    payload = decode_token(token)

    if not payload or payload.get("type") != "refresh":
        return None

    return payload




# from datetime import datetime, timedelta, UTC
# from jose import jwt, JWSError

# from app.core.config import settings


# def create_access_token(data: dict,) -> str:
#     to_encode = data.copy()

#     expire = datetime.now(UTC) + timedelta(
#         minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES
#     )

#     to_encode.update(
#         {"exp": expire}
#     )

#     return jwt.encode(
#         to_encode,
#         settings.SECRET_KEY,
#         algorithm=settings.ALGORITHM,
#     )

# def create_refresh_token(data: dict,) -> str:
#     to_encode = data.copy()

#     expire = datetime.now(UTC) + timedelta(
#         days=settings.REFRESH_TOKEN_EXPIRE_DAYS
#     )

#     to_encode.update(
#         {
#             "exp": expire,
#             "type": "refresh",
#         }
#     )

#     return jwt.encode(
#         to_encode,
#         settings.SECRET_KEY,
#         algorithm=settings.ALGORITHM,
#     )

# def decode_access_token(token: str, ) -> dict | None:
#     try:
#         payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM],)

#         return payload
    
#     except JWSError:
#         return None