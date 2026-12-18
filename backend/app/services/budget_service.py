from datetime import date
from decimal import Decimal

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.cache import cache
from app.core.logging import logger
from app.models.budget import Budget
from app.models.user import User
from app.repositories.budget_repository import BudgetRepository
from app.repositories.category_repository import CategoryRepository
from app.schemas.budget import BudgetResponse, BudgetUpsert
from app.schemas.category import CategoryResponse
from app.services.transaction_service import evaluate_budget_alerts_for_month


class BudgetService:
    """Async business logic for monthly budgets and real-time usage calculation."""

    def __init__(self, db: AsyncSession):
        self.db = db
        self.repo = BudgetRepository(db)
        self.cat_repo = CategoryRepository(db)

    def _to_response(
        self,
        budget: Budget,
        overall_spent: Decimal,
        per_cat_spent: dict[str, Decimal],
    ) -> BudgetResponse:
        spent = (
            per_cat_spent.get(budget.category_id, Decimal('0.00'))
            if budget.category_id is not None
            else overall_spent
        )
        limit_amt = Decimal(str(budget.amount))
        remaining = limit_amt - spent
        percentage = round(float((spent / limit_amt) * Decimal('100')), 1) if limit_amt > 0 else 0.0
        return BudgetResponse(
            id=budget.id,
            user_id=budget.user_id,
            category_id=budget.category_id,
            month=budget.month,
            amount=limit_amt,
            category=CategoryResponse.model_validate(budget.category) if budget.category else None,
            spent=round(float(spent), 2),
            remaining=round(float(remaining), 2),
            percentage=percentage,
            is_exceeded=spent > limit_amt,
            created_at=budget.created_at,
            updated_at=budget.updated_at,
        )

    async def list_budgets(self, user: User, month: str | None = None) -> list[BudgetResponse]:
        target_month = month or date.today().strftime('%Y-%m')
        budgets = await self.repo.list_by_user_and_month(user.id, target_month)
        if not budgets:
            return []
        overall_spent, per_cat_spent = await self.repo.get_month_expense_totals(
            user.id, target_month
        )
        return [self._to_response(b, overall_spent, per_cat_spent) for b in budgets]

    async def upsert_budget(self, user: User, payload: BudgetUpsert) -> BudgetResponse:
        category_id = payload.category_id or None
        if category_id is not None:
            cat = await self.cat_repo.get_by_id_for_user(category_id, user.id)
            if cat is None:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail='Selected expense category does not exist.',
                )
            if cat.type != 'expense':
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail='Budgets can only be assigned to expense categories.',
                )

        user_id = user.id
        budget = await self.repo.upsert(
            user_id=user_id,
            category_id=category_id,
            month=payload.month,
            amount=payload.amount,
        )
        # Re-hydrate user in case repo.upsert rolled back after a concurrent IntegrityError
        await self.db.refresh(user)
        # Single aggregation call reused for response
        overall_spent, per_cat_spent = await evaluate_budget_alerts_for_month(
            self.db, user, payload.month
        )
        await cache.delete(f'dashboard:{user_id}')
        await cache.delete_prefix(f'ai:{user_id}')
        logger.info('User %s saved budget %s for %s', user_id, budget.id, payload.month)
        return self._to_response(budget, overall_spent, per_cat_spent)

    async def delete_budget(self, user: User, budget_id: str) -> dict[str, bool]:
        budget = await self.repo.get_by_id_for_user(budget_id, user.id)
        if budget is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail='Budget record not found.',
            )
        await self.repo.delete(budget)
        await cache.delete_prefix(f'ai:{user.id}')
        logger.info('User %s deleted budget %s', user.id, budget_id)
        return {'deleted': True}
