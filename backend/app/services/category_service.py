from fastapi import HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.logging import logger
from app.models.user import User
from app.repositories.category_repository import CategoryRepository
from app.schemas.category import CategoryCreate, CategoryResponse


class CategoryService:
    """Async business logic for user-owned categories."""

    def __init__(self, db: AsyncSession):
        self.db = db
        self.repo = CategoryRepository(db)

    async def list_categories(
        self, user: User, cat_type: str | None = None
    ) -> list[CategoryResponse]:
        if cat_type and cat_type not in ('expense', 'income'):
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Category type must be 'expense' or 'income'.",
            )
        rows = await self.repo.list_by_user(user.id, cat_type=cat_type)
        return [CategoryResponse.model_validate(c) for c in rows]

    async def create_category(self, user: User, payload: CategoryCreate) -> CategoryResponse:
        if await self.repo.exists_duplicate(user.id, payload.name, payload.type):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f'Category "{payload.name}" already exists for {payload.type}.',
            )
        try:
            created = await self.repo.create(
                user_id=user.id,
                name=payload.name,
                cat_type=payload.type,
                color=payload.color,
                icon=payload.icon,
            )
        except IntegrityError as exc:
            await self.db.rollback()
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f'Category "{payload.name}" already exists for {payload.type}.',
            ) from exc
        logger.info('User %s created category %s', user.id, created.id)
        return CategoryResponse.model_validate(created)

    async def delete_category(self, user: User, category_id: str) -> dict[str, bool]:
        category = await self.repo.get_by_id_for_user(category_id, user.id)
        if category is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail='Category not found.',
            )
        if await self.repo.has_transactions(category_id, user.id):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail='Cannot delete a category that has existing transactions.',
            )
        await self.repo.delete(category)
        logger.info('User %s deleted category %s', user.id, category_id)
        return {'deleted': True}
