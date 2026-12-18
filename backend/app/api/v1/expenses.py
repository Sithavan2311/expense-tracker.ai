from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.transaction import (
    ExpenseCreate,
    ExpenseResponse,
    ExpenseUpdate,
    PaginatedExpensesResponse,
)
from app.services.transaction_service import TransactionService

router = APIRouter(prefix='/expenses', tags=['Expenses'])


@router.get('', response_model=PaginatedExpensesResponse, summary='List paginated expenses')
async def list_expenses(
    search: str = Query(default='', max_length=100),
    category_id: str = Query(default='', max_length=36),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=8, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> PaginatedExpensesResponse:
    return await TransactionService(db).list_expenses(
        current_user,
        search=search,
        category_id=category_id,
        page=page,
        page_size=page_size,
    )


@router.post(
    '',
    response_model=ExpenseResponse,
    status_code=status.HTTP_201_CREATED,
    summary='Create an expense record',
)
async def create_expense(
    payload: ExpenseCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ExpenseResponse:
    return await TransactionService(db).create_expense(current_user, payload)


@router.put('/{expense_id}', response_model=ExpenseResponse, summary='Update an expense record')
async def update_expense(
    expense_id: str,
    payload: ExpenseUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ExpenseResponse:
    return await TransactionService(db).update_expense(current_user, expense_id, payload)


@router.delete('/{expense_id}', summary='Delete an expense record')
async def delete_expense(
    expense_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, bool]:
    return await TransactionService(db).delete_expense(current_user, expense_id)
