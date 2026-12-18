from datetime import UTC, datetime, timedelta

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.category import Category
from app.models.password_reset import PasswordResetToken
from app.models.user import User

DEFAULT_STARTER_CATEGORIES = [
    ('Food & Dining', 'expense', '#f43f5e', 'Utensils'),
    ('Transport', 'expense', '#f59e0b', 'Car'),
    ('Housing & Bills', 'expense', '#8b5cf6', 'Home'),
    ('Shopping', 'expense', '#ec4899', 'ShoppingBag'),
    ('Salary', 'income', '#10b981', 'Briefcase'),
    ('Freelance', 'income', '#0ea5e9', 'Laptop'),
]


class UserRepository:
    """Async data-access layer for User persistence, starter categories, and password resets."""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_by_email(self, email: str) -> User | None:
        stmt = select(User).where(User.email == email.strip().lower())
        return await self.db.scalar(stmt)

    async def get_by_id(self, user_id: str) -> User | None:
        stmt = select(User).where(User.id == user_id)
        return await self.db.scalar(stmt)

    async def create_with_default_categories(
        self,
        *,
        full_name: str,
        email: str,
        password_hash: str,
    ) -> User:
        user = User(
            full_name=full_name,
            email=email.strip().lower(),
            password_hash=password_hash,
        )
        self.db.add(user)
        await self.db.flush()

        for name, cat_type, color, icon in DEFAULT_STARTER_CATEGORIES:
            self.db.add(
                Category(
                    user_id=user.id,
                    name=name,
                    type=cat_type,
                    color=color,
                    icon=icon,
                )
            )
        await self.db.commit()
        await self.db.refresh(user)
        return user

    async def update(
        self,
        user: User,
        *,
        full_name: str | None = None,
        currency: str | None = None,
        monthly_budget_alert_pct: int | None = None,
    ) -> User:
        if full_name is not None:
            user.full_name = full_name
        if currency is not None:
            user.currency = currency
        if monthly_budget_alert_pct is not None:
            user.monthly_budget_alert_pct = monthly_budget_alert_pct
        await self.db.commit()
        await self.db.refresh(user)
        return user

    async def create_password_reset_token(
        self,
        *,
        user_id: str,
        token_hash: str,
        ttl_minutes: int = 15,
    ) -> PasswordResetToken:
        # Remove prior unused tokens for this user so only the latest reset link is active
        await self.db.execute(
            delete(PasswordResetToken).where(
                PasswordResetToken.user_id == user_id,
                PasswordResetToken.used_at.is_(None),
            )
        )
        now = datetime.now(UTC)
        record = PasswordResetToken(
            user_id=user_id,
            token_hash=token_hash,
            expires_at=now + timedelta(minutes=ttl_minutes),
        )
        self.db.add(record)
        await self.db.commit()
        await self.db.refresh(record)
        return record

    async def get_reset_token_by_hash(self, token_hash: str) -> PasswordResetToken | None:
        stmt = select(PasswordResetToken).where(PasswordResetToken.token_hash == token_hash)
        return await self.db.scalar(stmt)

    async def consume_reset_and_update_password(
        self,
        *,
        reset_record: PasswordResetToken,
        user: User,
        new_password_hash: str,
    ) -> None:
        reset_record.used_at = datetime.now(UTC)
        user.password_hash = new_password_hash
        await self.db.commit()
