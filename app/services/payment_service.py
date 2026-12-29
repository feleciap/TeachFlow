from datetime import date, datetime, time

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.models.schedule import Booking, BookingStatus, Lesson, Package, Payment
from app.models.student import Student
from app.schemas.schedule import PackageCreate, PackageRead, PackageSummary, PaymentCreate, PaymentRead
from app.services.money import Money, allocate, balance
from app.services.package_rules import room_for_new, summarize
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


    # --- абонементы: ученик купил N занятий ---

    async def packages(self, student_id: int) -> list[Package]:
        result = await self.session.execute(
            select(Package)
            .where(Package.workspace_id == self.ws, Package.student_id == student_id)
            .order_by(Package.starts_on.desc(), Package.id.desc())
        )

        return list(result.scalars())

    async def _counted(self, student_id: int, since: date) -> tuple[int, int]:
        """Занятия ученика (не отменены, не отклонены) начиная с даты: сколько прошло и сколько впереди."""
        now = local_now(settings.LOCAL_UTC_OFFSET_MINUTES)

        rows = await self.session.execute(
            select(Lesson.start_at <= now, func.count())
            .select_from(Booking)
            .join(Lesson, Booking.lesson_id == Lesson.id)
            .where(
                Booking.workspace_id == self.ws,
                Booking.student_id == student_id,
                Booking.status.in_(COUNTED),
                Lesson.start_at >= datetime.combine(since, time.min),
            )
            .group_by(Lesson.start_at <= now)
        )

        past = future = 0

        for is_past, count in rows.all():
            if is_past:
                past = count
            else:
                future = count

        return past, future

    async def package_summary(self, student_id: int) -> PackageSummary:
        packages = await self.packages(student_id)

        if not packages:
            return PackageSummary()

        past, future = await self._counted(student_id, min(p.starts_on for p in packages))
        balance_ = summarize(sum(p.lessons for p in packages), past, future)

        return PackageSummary(
            has_package=True,
            total=balance_.total,
            used=balance_.used,
            planned=balance_.planned,
            left=balance_.left,
            overdrawn=balance_.overdrawn,
            packages=[
                PackageRead(id=p.id, lessons=p.lessons, starts_on=p.starts_on, note=p.note, created_at=p.created_at)
                for p in packages
            ],
        )

    async def package_room(self, student_ids: set[int]) -> dict[int, int]:
        """Для учеников с абонементом: сколько занятий ещё можно назначить. Остальные не ограничены."""
        result: dict[int, int] = {}

        for student_id in student_ids:
            packages = await self.packages(student_id)

            if not packages:
                continue

            past, future = await self._counted(student_id, min(p.starts_on for p in packages))
            result[student_id] = room_for_new(sum(p.lessons for p in packages), past + future)

        return result

    async def add_package(self, student_id: int, data: PackageCreate) -> PackageSummary:
        await self._student(student_id)

        today = local_now(settings.LOCAL_UTC_OFFSET_MINUTES).date()
        note = (data.note or "").strip() or None

        self.session.add(
            Package(workspace_id=self.ws, student_id=student_id, lessons=data.lessons, starts_on=today, note=note)
        )

        if data.amount:
            self.session.add(
                Payment(
                    workspace_id=self.ws,
                    student_id=student_id,
                    amount=data.amount,
                    note=note or f"Абонемент: {data.lessons} зан.",
                )
            )

        await self.session.flush()
        await self.reallocate(student_id)
        await self.session.commit()

        return await self.package_summary(student_id)

    async def delete_package(self, package_id: int) -> None:
        package = await self.session.get(Package, package_id)

        if package is None or package.workspace_id != self.ws:
            raise _error(status.HTTP_404_NOT_FOUND, "Package not found")

        await self.session.delete(package)
        await self.session.commit()
