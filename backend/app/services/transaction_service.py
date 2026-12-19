from decimal import Decimal

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.cache import cache
from app.core.logging import logger
from app.models.budget import Budget
from app.models.category import Category
from app.models.expense import Expense
from app.models.income import Income
from app.models.notification import Notification
from app.models.user import User
from app.repositories.budget_repository import BudgetRepository
from app.repositories.category_repository import CategoryRepository
from app.repositories.transaction_repository import TransactionRepository
from app.schemas.transaction import (
    ExpenseCreate,
    ExpenseResponse,
    ExpenseUpdate,
    IncomeCreate,
    IncomeResponse,
    IncomeUpdate,
    PaginatedExpensesResponse,
    PaginatedIncomeResponse,
)


async def evaluate_budget_alerts_for_month(
    db: AsyncSession,
    user: User,
    month: str,
) -> tuple[Decimal, dict[str, Decimal]]:
    """
    Create non-duplicate budget threshold alerts using index-friendly date bounds.
    Returns (overall_spent, per_category_spent) so callers avoid duplicate SQL queries.
    """
    budget_repo = BudgetRepository(db)
    budgets = list(
        (
            await db.scalars(
                select(Budget).where(Budget.user_id == user.id, Budget.month == month)
            )
        ).all()
    )
    overall_spent, per_cat_spent = await budget_repo.get_month_expense_totals(user.id, month)
    if not budgets:
        return overall_spent, per_cat_spent

    cat_ids = [b.category_id for b in budgets if b.category_id is not None]
    cat_names: dict[str, str] = {}
    if cat_ids:
        cat_rows = (
            await db.scalars(
                select(Category).where(Category.user_id == user.id, Category.id.in_(cat_ids))
            )
        ).all()
        cat_names = {c.id: c.name for c in cat_rows}

    created_any = False
    for budget in budgets:
        spent = (
            per_cat_spent.get(budget.category_id, Decimal('0.00'))
            if budget.category_id is not None
            else overall_spent
        )
        limit_amt = Decimal(str(budget.amount))
        if limit_amt <= 0:
            continue

        pct = (spent / limit_amt) * Decimal('100')
        cat_name = (
            cat_names.get(budget.category_id, 'Category')
            if budget.category_id is not None
            else 'Overall Monthly Budget'
        )

        if pct >= Decimal('100'):
            level = 'danger'
            title = f'Budget Exceeded: {cat_name}'
            message = f'You spent {spent:.2f} of {limit_amt:.2f} for {month}.'
        elif pct >= Decimal(str(user.monthly_budget_alert_pct)):
            level = 'warning'
            title = f'Budget Warning: {cat_name}'
            message = f'You reached {pct:.0f}% of your {month} budget.'
        else:
            continue

        duplicate = await db.scalar(
            select(Notification.id).where(
                Notification.user_id == user.id,
                Notification.is_read.is_(False),
                Notification.title == title,
                Notification.message == message,
            )
        )
        if duplicate is None:
            db.add(
                Notification(
                    user_id=user.id,
                    title=title,
                    message=message,
                    level=level,
                    is_read=False,
                )
            )
            created_any = True

    if created_any:
        await db.commit()
    return overall_spent, per_cat_spent


class TransactionService:
    """Async business logic for Expenses and Income with strict ownership & cache invalidation."""

    def __init__(self, db: AsyncSession):
        self.db = db
        self.repo = TransactionRepository(db)
        self.cat_repo = CategoryRepository(db)

    async def _invalidate_user_analytics_cache(self, user_id: str) -> None:
        await cache.delete(f'dashboard:{user_id}')
        await cache.delete_prefix(f'ai:{user_id}')

    async def _require_owned_category(
        self, user_id: str, category_id: str, expected_type: str
    ) -> Category:
        category = await self.cat_repo.get_by_id_for_user(category_id, user_id)
        if category is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail='Selected category does not exist.',
            )
        if category.type != expected_type:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f'Selected category must be of type "{expected_type}".',
            )
        return category

    # --- Expenses ---
    async def list_expenses(
        self, user: User, *, search: str = '', category_id: str = '', page: int = 1, page_size: int = 8
    ) -> PaginatedExpensesResponse:
        result = await self.repo.list_paginated(
            model=Expense,
            date_column=Expense.expense_date,
            user_id=user.id,
            search=search,
            category_id=category_id,
            page=page,
            page_size=page_size,
        )
        return PaginatedExpensesResponse(
            items=[ExpenseResponse.model_validate(item) for item in result['items']],
            total=result['total'],
            page=result['page'],
            page_size=result['page_size'],
            total_pages=result['total_pages'],
        )

    async def create_expense(self, user: User, payload: ExpenseCreate) -> ExpenseResponse:
        await self._require_owned_category(user.id, payload.category_id, 'expense')
        created = await self.repo.create_expense(
            user_id=user.id,
            category_id=payload.category_id,
            amount=payload.amount,
            currency=user.currency,
            merchant=payload.merchant,
            description=payload.description,
            expense_date=payload.expense_date,
            splits=payload.splits,
        )
        await evaluate_budget_alerts_for_month(self.db, user, payload.expense_date.strftime('%Y-%m'))
        await self._invalidate_user_analytics_cache(user.id)
        logger.info('User %s created expense %s', user.id, created.id)
        return ExpenseResponse.model_validate(created)

    async def update_expense(
        self, user: User, expense_id: str, payload: ExpenseUpdate
    ) -> ExpenseResponse:
        existing = await self.repo.get_by_id_for_user(Expense, expense_id, user.id)
        if existing is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail='Expense record not found.',
            )
        await self._require_owned_category(user.id, payload.category_id, 'expense')
        updated = await self.repo.update_expense(
            existing,
            category_id=payload.category_id,
            amount=payload.amount,
            merchant=payload.merchant,
            description=payload.description,
            expense_date=payload.expense_date,
            splits=payload.splits,
        )
        await evaluate_budget_alerts_for_month(self.db, user, payload.expense_date.strftime('%Y-%m'))
        await self._invalidate_user_analytics_cache(user.id)
        logger.info('User %s updated expense %s', user.id, expense_id)
        return ExpenseResponse.model_validate(updated)

    async def delete_expense(self, user: User, expense_id: str) -> dict[str, bool]:
        existing = await self.repo.get_by_id_for_user(Expense, expense_id, user.id)
        if existing is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail='Expense record not found.',
            )
        await self.repo.delete(existing)
        await self._invalidate_user_analytics_cache(user.id)
        logger.info('User %s deleted expense %s', user.id, expense_id)
        return {'deleted': True}

    # --- Income ---
    async def list_income(
        self, user: User, *, search: str = '', category_id: str = '', page: int = 1, page_size: int = 8
    ) -> PaginatedIncomeResponse:
        result = await self.repo.list_paginated(
            model=Income,
            date_column=Income.income_date,
            user_id=user.id,
            search=search,
            category_id=category_id,
            page=page,
            page_size=page_size,
        )
        return PaginatedIncomeResponse(
            items=[IncomeResponse.model_validate(item) for item in result['items']],
            total=result['total'],
            page=result['page'],
            page_size=result['page_size'],
            total_pages=result['total_pages'],
        )

    async def create_income(self, user: User, payload: IncomeCreate) -> IncomeResponse:
        await self._require_owned_category(user.id, payload.category_id, 'income')
        created = await self.repo.create_income(
            user_id=user.id,
            category_id=payload.category_id,
            amount=payload.amount,
            currency=user.currency,
            source=payload.source,
            merchant=payload.merchant,
            description=payload.description,
            income_date=payload.income_date,
        )
        await self._invalidate_user_analytics_cache(user.id)
        logger.info('User %s created income %s', user.id, created.id)
        return IncomeResponse.model_validate(created)

    async def update_income(
        self, user: User, income_id: str, payload: IncomeUpdate
    ) -> IncomeResponse:
        existing = await self.repo.get_by_id_for_user(Income, income_id, user.id)
        if existing is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail='Income record not found.',
            )
        await self._require_owned_category(user.id, payload.category_id, 'income')
        updated = await self.repo.update_income(
            existing,
            category_id=payload.category_id,
            amount=payload.amount,
            source=payload.source,
            merchant=payload.merchant,
            description=payload.description,
            income_date=payload.income_date,
        )
        await self._invalidate_user_analytics_cache(user.id)
        logger.info('User %s updated income %s', user.id, income_id)
        return IncomeResponse.model_validate(updated)

    async def delete_income(self, user: User, income_id: str) -> dict[str, bool]:
        existing = await self.repo.get_by_id_for_user(Income, income_id, user.id)
        if existing is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail='Income record not found.',
            )
        await self.repo.delete(existing)
        await self._invalidate_user_analytics_cache(user.id)
        logger.info('User %s deleted income %s', user.id, income_id)
        return {'deleted': True}
