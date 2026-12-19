import math
from datetime import date
from decimal import Decimal

from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload, selectinload

from app.models.category import Category
from app.models.expense import Expense
from app.models.expense_split import ExpenseSplit
from app.models.income import Income


def escape_like(term: str) -> str:
    """Escape SQL LIKE wildcards so user input is matched literally."""
    return term.replace('\\', '\\\\').replace('%', '\\%').replace('_', '\\_')


class TransactionRepository:
    """Shared async user-isolated data access for Expense and Income records."""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def list_paginated(
        self,
        *,
        model: type[Expense] | type[Income],
        date_column,
        user_id: str,
        search: str = '',
        category_id: str = '',
        page: int = 1,
        page_size: int = 8,
    ) -> dict:
        filters = [model.user_id == user_id]
        if category_id:
            filters.append(model.category_id == category_id)

        query = select(model).options(joinedload(model.category)).where(*filters)
        if model is Expense:
            query = query.options(selectinload(Expense.splits))

        trimmed = search.strip()
        if trimmed:
            pattern = f'%{escape_like(trimmed)}%'
            search_clauses = [
                model.description.ilike(pattern, escape='\\'),
                Category.name.ilike(pattern, escape='\\'),
            ]
            if hasattr(model, 'source'):
                search_clauses.append(model.source.ilike(pattern, escape='\\'))
            if hasattr(model, 'merchant'):
                search_clauses.append(model.merchant.ilike(pattern, escape='\\'))
            query = query.join(Category, model.category_id == Category.id).where(
                or_(*search_clauses)
            )

        count_stmt = select(func.count()).select_from(query.order_by(None).subquery())
        total = int((await self.db.scalar(count_stmt)) or 0)
        total_pages = max(1, math.ceil(total / page_size))
        safe_page = min(max(1, page), total_pages)
        offset = (safe_page - 1) * page_size

        items_stmt = (
            query.order_by(date_column.desc(), model.created_at.desc())
            .offset(offset)
            .limit(page_size)
        )
        items_result = await self.db.scalars(items_stmt)
        items = list(items_result.all())

        return {
            'items': items,
            'total': total,
            'page': safe_page,
            'page_size': page_size,
            'total_pages': total_pages,
        }

    async def get_by_id_for_user(
        self,
        model: type[Expense] | type[Income],
        record_id: str,
        user_id: str,
    ):
        stmt = (
            select(model)
            .options(joinedload(model.category))
            .where(model.id == record_id, model.user_id == user_id)
        )
        if model is Expense:
            stmt = stmt.options(selectinload(Expense.splits))
        return await self.db.scalar(stmt)

    async def create_expense(
        self,
        *,
        user_id: str,
        category_id: str,
        amount: Decimal,
        currency: str = 'USD',
        merchant: str = '',
        description: str,
        expense_date: date,
        splits: list | None = None,
    ) -> Expense:
        expense = Expense(
            user_id=user_id,
            category_id=category_id,
            amount=amount,
            currency=currency,
            merchant=merchant,
            description=description,
            expense_date=expense_date,
        )
        self.db.add(expense)
        await self.db.flush()
        for split in splits or []:
            self.db.add(
                ExpenseSplit(
                    expense_id=expense.id,
                    person_name=split.person_name,
                    amount=split.amount,
                )
            )
        await self.db.commit()
        return await self.get_by_id_for_user(Expense, expense.id, user_id)

    async def update_expense(
        self,
        expense: Expense,
        *,
        category_id: str,
        amount: Decimal,
        merchant: str = '',
        description: str,
        expense_date: date,
        splits: list | None = None,
    ) -> Expense:
        expense.category_id = category_id
        expense.amount = amount
        expense.merchant = merchant
        expense.description = description
        expense.expense_date = expense_date
        # Replace splits wholesale with the submitted list
        existing = await self.db.scalars(
            select(ExpenseSplit).where(ExpenseSplit.expense_id == expense.id)
        )
        for old in list(existing.all()):
            await self.db.delete(old)
        await self.db.flush()
        for split in splits or []:
            self.db.add(
                ExpenseSplit(
                    expense_id=expense.id,
                    person_name=split.person_name,
                    amount=split.amount,
                )
            )
        await self.db.commit()
        # expire_on_commit=False keeps stale relationship collections; reload splits only
        self.db.expire(expense, ['splits'])
        return await self.get_by_id_for_user(Expense, expense.id, expense.user_id)

    async def create_income(
        self,
        *,
        user_id: str,
        category_id: str,
        amount: Decimal,
        currency: str = 'USD',
        source: str,
        merchant: str = '',
        description: str,
        income_date: date,
    ) -> Income:
        income = Income(
            user_id=user_id,
            category_id=category_id,
            amount=amount,
            currency=currency,
            source=source,
            merchant=merchant,
            description=description,
            income_date=income_date,
        )
        self.db.add(income)
        await self.db.commit()
        return await self.get_by_id_for_user(Income, income.id, user_id)

    async def update_income(
        self,
        income: Income,
        *,
        category_id: str,
        amount: Decimal,
        source: str,
        merchant: str = '',
        description: str,
        income_date: date,
    ) -> Income:
        income.category_id = category_id
        income.amount = amount
        income.source = source
        income.merchant = merchant
        income.description = description
        income.income_date = income_date
        await self.db.commit()
        return await self.get_by_id_for_user(Income, income.id, income.user_id)

    async def delete(self, record: Expense | Income) -> None:
        await self.db.delete(record)
        await self.db.commit()
