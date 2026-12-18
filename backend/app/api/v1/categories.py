from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.category import CategoryCreate, CategoryResponse
from app.services.category_service import CategoryService

router = APIRouter(prefix='/categories', tags=['Categories'])


@router.get('', response_model=list[CategoryResponse], summary='List categories for current user')
async def list_categories(
    type: str | None = Query(default=None, description="Optional filter: 'expense' or 'income'"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[CategoryResponse]:
    return await CategoryService(db).list_categories(current_user, cat_type=type)


@router.post(
    '',
    response_model=CategoryResponse,
    status_code=status.HTTP_201_CREATED,
    summary='Create a custom category',
)
async def create_category(
    payload: CategoryCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> CategoryResponse:
    return await CategoryService(db).create_category(current_user, payload)


@router.delete('/{category_id}', summary='Delete an unused category')
async def delete_category(
    category_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, bool]:
    return await CategoryService(db).delete_category(current_user, category_id)
