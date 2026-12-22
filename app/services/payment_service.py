from datetime import datetime

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.models.schedule import Booking, BookingStatus, Lesson, Payment
from app.models.student import Student
from app.schemas.schedule import PaymentCreate, PaymentRead
from app.services.money import Money, allocate, balance
from app.services.slots import local_now


COUNTED = (BookingStatus.CONFIRMED, BookingStatus.COMPLETED)


def _error(code: int, detail: str) -> HTTPException:
    return HTTPException(status_code=code, detail=detail)


class PaymentService:
    """Оплаты одного пространства: учитель вносит деньги, занятия закрываются по порядку."""

    def __init__(self, session: AsyncSession, ws: int):
        self.session = session
        self.ws = ws

    async def _student(self, student_id: int) -> Student:
        student = await self.session.get(Student, student_id)

        if student is None or student.workspace_id != self.ws:
            raise _error(status.HTTP_404_NOT_FOUND, "Student not found")

        return student

    async def payments(self, student_id: int) -> list[Payment]:
        result = await self.session.execute(
            select(Payment)
            .where(Payment.workspace_id == self.ws, Payment.student_id == student_id)
            .order_by(Payment.created_at.desc(), Payment.id.desc())
        )

        return list(result.scalars())

    async def reallocate(self, student_id: int) -> Money:
        """Пересчитать отметки «оплачено» по внесённым деньгам. Коммитит вызывающий."""
        paid_total = sum(p.amount for p in await self.payments(student_id))

        bookings = list(
            (
                await self.session.execute(
                    select(Booking)
                    .join(Lesson, Booking.lesson_id == Lesson.id)
                    .where(
                        Booking.workspace_id == self.ws,
                        Booking.student_id == student_id,
                        Booking.status.in_(COUNTED),
                        Booking.price.is_not(None),
                    )
                    .order_by(Lesson.start_at, Booking.id)
                    .execution_options(populate_existing=True)
                )
            )
            .scalars()
            .unique()
        )

        flags = allocate([b.price or 0 for b in bookings], paid_total)
        now: datetime = local_now(settings.LOCAL_UTC_OFFSET_MINUTES)

        past_prices: list[int] = []
        past_flags: list[bool] = []

        for booking, flag in zip(bookings, flags):
            if booking.paid != flag:
                booking.paid = flag

            if booking.lesson.start_at <= now:
                past_prices.append(booking.price or 0)
                past_flags.append(flag)

        return balance(past_prices, paid_total, past_flags)

    async def add(self, student_id: int, data: PaymentCreate) -> PaymentRead:
        await self._student(student_id)

        payment = Payment(
            workspace_id=self.ws,
            student_id=student_id,
            amount=data.amount,
            note=(data.note or "").strip() or None,
        )
        self.session.add(payment)
        await self.session.flush()

        await self.reallocate(student_id)
        await self.session.commit()

        return PaymentRead(id=payment.id, amount=payment.amount, note=payment.note, created_at=payment.created_at)

    async def delete(self, payment_id: int) -> None:
        payment = await self.session.get(Payment, payment_id)

        if payment is None or payment.workspace_id != self.ws:
            raise _error(status.HTTP_404_NOT_FOUND, "Payment not found")

        student_id = payment.student_id

        await self.session.delete(payment)
        await self.session.flush()
        await self.reallocate(student_id)
        await self.session.commit()
