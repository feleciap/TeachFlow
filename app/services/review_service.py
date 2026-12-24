from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.review import Review
from app.models.user import User
from app.schemas.review import ExternalReviewCreate, ReviewRead, ReviewsRead, ReviewWrite
from app.services.learning_service import LearningService
from app.services.naming import display_name

PUBLIC_LIMIT = 30


def _error(code: int, detail: str) -> HTTPException:
    return HTTPException(status_code=code, detail=detail)


def to_read(review: Review) -> ReviewRead:
    return ReviewRead(
        id=review.id,
        kind=review.kind,
        author_name=review.author_name,
        rating=review.rating,
        text=review.text,
        source=review.source,
        link=review.link,
        photos=list(review.photos or []),
        hidden=review.hidden,
        created_at=review.created_at,
    )


def short_name(user: User) -> str:
    """Имя для отзыва: «Анна К.», чтобы не показывать фамилию целиком. Почту и @ник не раскрываем."""
    first = (user.first_name or "").strip()
    last = (user.last_name or "").strip()

    if first and last:
        return f"{first} {last[0]}."

    return first or "Родитель"


def summarize(ratings: list[int]) -> float | None:
    return round(sum(ratings) / len(ratings), 1) if ratings else None


class ReviewService:
    def __init__(self, session: AsyncSession, ws: int):
        self.session = session
        self.ws = ws

    async def _all(self, include_hidden: bool) -> list[Review]:
        stmt = select(Review).where(Review.workspace_id == self.ws)

        if not include_hidden:
            stmt = stmt.where(Review.hidden.is_(False))

        result = await self.session.execute(stmt.order_by(Review.created_at.desc(), Review.id.desc()))

        return list(result.scalars())

    async def listing(self, include_hidden: bool) -> ReviewsRead:
        reviews = await self._all(include_hidden)
        visible = [r for r in reviews if not r.hidden]
        ratings = [r.rating for r in visible if r.rating is not None]

        items = reviews if include_hidden else reviews[:PUBLIC_LIMIT]

        return ReviewsRead(average=summarize(ratings), count=len(visible), items=[to_read(r) for r in items])

    async def mine(self, user: User) -> ReviewRead | None:
        review = await self._own(user)

        return to_read(review) if review else None

    async def _own(self, user: User) -> Review | None:
        return await self.session.scalar(
            select(Review).where(
                Review.workspace_id == self.ws,
                Review.author_id == user.id,
                Review.kind == "parent",
            )
        )

    async def write(self, user: User, data: ReviewWrite) -> ReviewRead:
        # Писать могут родители, которых учитель уже подтвердил: так отзывы остаются настоящими.
        if not await LearningService(self.session, self.ws)._linked_student_ids(user):
            raise _error(status.HTTP_403_FORBIDDEN, "Only parents of students can review")

        review = await self._own(user)

        if review is None:
            review = Review(workspace_id=self.ws, author_id=user.id, kind="parent", author_name=short_name(user))
            self.session.add(review)

        review.author_name = short_name(user)
        review.rating = data.rating
        review.text = data.text.strip()
        review.photos = data.photos

        try:
            await self.session.commit()
        except IntegrityError:
            await self.session.rollback()
            raise _error(status.HTTP_409_CONFLICT, "Review already exists")

        await self.session.refresh(review)

        return to_read(review)

    async def delete_mine(self, user: User) -> None:
        review = await self._own(user)

        if review is None:
            raise _error(status.HTTP_404_NOT_FOUND, "Review not found")

        await self.session.delete(review)
        await self.session.commit()

    async def add_external(self, data: ExternalReviewCreate) -> ReviewRead:
        if not (data.text or data.link or data.photos):
            raise _error(status.HTTP_400_BAD_REQUEST, "Review is empty")

        review = Review(
            workspace_id=self.ws,
            author_id=None,
            kind="external",
            author_name=data.author_name.strip(),
            rating=data.rating,
            text=data.text,
            source=data.source,
            link=data.link,
            photos=data.photos,
        )
        self.session.add(review)
        await self.session.commit()
        await self.session.refresh(review)

        return to_read(review)

    async def _load(self, review_id: int) -> Review:
        review = await self.session.get(Review, review_id)

        if review is None or review.workspace_id != self.ws:
            raise _error(status.HTTP_404_NOT_FOUND, "Review not found")

        return review

    async def set_hidden(self, review_id: int, hidden: bool) -> ReviewRead:
        review = await self._load(review_id)
        review.hidden = hidden
        await self.session.commit()
        await self.session.refresh(review)

        return to_read(review)

    async def delete(self, review_id: int) -> None:
        review = await self._load(review_id)

        # Отзыв родителя учитель только скрывает: удалить его может сам автор.
        if review.kind == "parent":
            raise _error(status.HTTP_403_FORBIDDEN, "Not enough permissions")

        await self.session.delete(review)
        await self.session.commit()
