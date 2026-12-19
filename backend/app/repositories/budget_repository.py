from datetime import date
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload

from app.models.budget import Budget
from app.models.expense import Expense, your_share_expr


def month_date_bounds(month: str) -> tuple[date, date]:
    """Return [start_date, next_month_start_date) for index-friendly date filtering."""
    year, mon = map(int, month.split('-'))
    start = date(year, mon, 1)
    next_start = date(year + 1, 1, 1) if mon == 12 else date(year, mon + 1, 1)
    return start, next_start


class BudgetRepository:
    """Async data-access layer for user-isolated monthly budgets."""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def list_by_user_and_month(self, user_id: str, month: str) -> list[Budget]:
        stmt = (
            select(Budget)
            .options(joinedload(Budget.category))
            .where(Budget.user_id == user_id, Budget.month == month)
            .order_by(Budget.category_id.is_(None).desc(), Budget.created_at.asc())
        )
        result = await self.db.scalars(stmt)
        return list(result.all())

    async def get_for_upsert(
        self, user_id: str, month: str, category_id: str | None
    ) -> Budget | None:
        stmt = select(Budget).where(
            Budget.user_id == user_id,
            Budget.month == month,
            Budget.category_id == category_id if category_id is not None else Budget.category_id.is_(None),
        )
        return await self.db.scalar(stmt)

    async def get_by_id_for_user(self, budget_id: str, user_id: str) -> Budget | None:
        stmt = (
            select(Budget)
            .options(joinedload(Budget.category))
            .where(Budget.id == budget_id, Budget.user_id == user_id)
        )
        return await self.db.scalar(stmt)

    async def upsert(
        self,
        *,
        user_id: str,
        category_id: str | None,
        month: str,
        amount: Decimal,
    ) -> Budget:
        existing = await self.get_for_upsert(user_id, month, category_id)
        if existing is not None:
            existing.amount = amount
            await self.db.commit()
            return await self.get_by_id_for_user(existing.id, user_id)

        budget = Budget(
            user_id=user_id,
            category_id=category_id,
            month=month,
            amount=amount,
        )
        self.db.add(budget)
        try:
            await self.db.commit()
            return await self.get_by_id_for_user(budget.id, user_id)
        except IntegrityError:
            # Handle concurrent insert race cleanly via idempotent update
            await self.db.rollback()
            concurrent_existing = await self.get_for_upsert(user_id, month, category_id)
            if concurrent_existing is None:
                raise
            concurrent_existing.amount = amount
            await self.db.commit()
            return await self.get_by_id_for_user(concurrent_existing.id, user_id)

    async def delete(self, budget: Budget) -> None:
        await self.db.delete(budget)
        await self.db.commit()

    async def get_month_expense_totals(
        self, user_id: str, month: str
    ) -> tuple[Decimal, dict[str, Decimal]]:
        """Return (overall_spent, {category_id: spent}) using index-friendly date bounds."""
        start_date, next_month_start = month_date_bounds(month)
        stmt = (
            select(Expense.category_id, func.coalesce(func.sum(your_share_expr()), 0))
            .where(
                Expense.user_id == user_id,
                Expense.expense_date >= start_date,
                Expense.expense_date < next_month_start,
            )
            .group_by(Expense.category_id)
        )
        rows = (await self.db.execute(stmt)).all()
        per_category: dict[str, Decimal] = {}
        total = Decimal('0.00')
        for cat_id, cat_sum in rows:
            val = Decimal(str(cat_sum))
            per_category[cat_id] = val
            total += val
        return total, per_category
