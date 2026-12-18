from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.transaction import (
    IncomeCreate,
    IncomeResponse,
    IncomeUpdate,
    PaginatedIncomeResponse,
)
from app.services.transaction_service import TransactionService

router = APIRouter(prefix='/income', tags=['Income'])


@router.get('', response_model=PaginatedIncomeResponse, summary='List paginated income records')
async def list_income(
    search: str = Query(default='', max_length=100),
    category_id: str = Query(default='', max_length=36),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=8, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> PaginatedIncomeResponse:
    return await TransactionService(db).list_income(
        current_user,
        search=search,
        category_id=category_id,
        page=page,
        page_size=page_size,
    )


@router.post(
    '',
    response_model=IncomeResponse,
    status_code=status.HTTP_201_CREATED,
    summary='Create an income record',
)
async def create_income(
    payload: IncomeCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> IncomeResponse:
    return await TransactionService(db).create_income(current_user, payload)


@router.put('/{income_id}', response_model=IncomeResponse, summary='Update an income record')
async def update_income(
    income_id: str,
    payload: IncomeUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> IncomeResponse:
    return await TransactionService(db).update_income(current_user, income_id, payload)


@router.delete('/{income_id}', summary='Delete an income record')
async def delete_income(
    income_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, bool]:
    return await TransactionService(db).delete_income(current_user, income_id)
