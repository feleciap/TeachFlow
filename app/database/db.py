from sqlalchemy.ext.asyncio import (AsyncSession, async_sessionmaker, create_async_engine)

from app.core.config import settings

# Все модели подключаются здесь, чтобы SQLAlchemy знал о каждой таблице при старте.
import app.models.invite  # noqa: F401
import app.models.learning  # noqa: F401
import app.models.material  # noqa: F401
import app.models.review  # noqa: F401
import app.models.schedule  # noqa: F401
import app.models.student  # noqa: F401
import app.models.user  # noqa: F401
import app.models.workspace  # noqa: F401

engine = create_async_engine(
    settings.DATABASE_URL,
    echo=settings.DEBUG
    )

AsyncSessionLocal = async_sessionmaker(
    bind=engine, 
    class_=AsyncSession,
    expire_on_commit=False,
)
