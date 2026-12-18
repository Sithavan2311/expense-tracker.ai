from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.budget import BudgetResponse, BudgetUpsert
from app.services.budget_service import BudgetService

router = APIRouter(prefix='/budgets', tags=['Budgets'])


@router.get('', response_model=list[BudgetResponse], summary='List monthly budgets with usage stats')
async def list_budgets(
    month: str | None = Query(default=None, pattern=r'^\d{4}-(0[1-9]|1[0-2])$'),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[BudgetResponse]:
    return await BudgetService(db).list_budgets(current_user, month=month)


@router.post('', response_model=BudgetResponse, summary='Create or update a monthly budget')
async def upsert_budget(
    payload: BudgetUpsert,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> BudgetResponse:
    return await BudgetService(db).upsert_budget(current_user, payload)


@router.delete('/{budget_id}', summary='Delete a monthly budget')
async def delete_budget(
    budget_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, bool]:
    return await BudgetService(db).delete_budget(current_user, budget_id)
