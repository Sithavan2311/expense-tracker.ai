from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.category import Category
from app.models.expense import Expense
from app.models.income import Income


class CategoryRepository:
    """Async data-access layer for user-scoped expense and income categories."""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def list_by_user(self, user_id: str, cat_type: str | None = None) -> list[Category]:
        stmt = select(Category).where(Category.user_id == user_id)
        if cat_type:
            stmt = stmt.where(Category.type == cat_type)
        stmt = stmt.order_by(Category.type.asc(), Category.name.asc())
        result = await self.db.scalars(stmt)
        return list(result.all())

    async def get_by_id_for_user(self, category_id: str, user_id: str) -> Category | None:
        stmt = select(Category).where(
            Category.id == category_id,
            Category.user_id == user_id,
        )
        return await self.db.scalar(stmt)

    async def exists_duplicate(self, user_id: str, name: str, cat_type: str) -> bool:
        stmt = select(Category.id).where(
            Category.user_id == user_id,
            Category.type == cat_type,
            func.lower(Category.name) == name.strip().lower(),
        )
        return (await self.db.scalar(stmt)) is not None

    async def has_transactions(self, category_id: str, user_id: str) -> bool:
        exp_exists = await self.db.scalar(
            select(Expense.id)
            .where(Expense.user_id == user_id, Expense.category_id == category_id)
            .limit(1)
        )
        if exp_exists is not None:
            return True
        inc_exists = await self.db.scalar(
            select(Income.id)
            .where(Income.user_id == user_id, Income.category_id == category_id)
            .limit(1)
        )
        return inc_exists is not None

    async def create(
        self,
        *,
        user_id: str,
        name: str,
        cat_type: str,
        color: str,
        icon: str,
    ) -> Category:
        category = Category(
            user_id=user_id,
            name=name,
            type=cat_type,
            color=color,
            icon=icon,
        )
        self.db.add(category)
        await self.db.commit()
        await self.db.refresh(category)
        return category

    async def delete(self, category: Category) -> None:
        await self.db.delete(category)
        await self.db.commit()
