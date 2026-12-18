from datetime import UTC, datetime, timedelta

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.category import Category
from app.models.password_reset import PasswordResetToken
from app.models.user import User

DEFAULT_STARTER_CATEGORIES = [
    # Everyday
    ('Food & Dining', 'expense', '#f43f5e', 'Utensils'),
    ('Groceries', 'expense', '#22c55e', 'ShoppingBasket'),
    ('Transport', 'expense', '#f59e0b', 'Car'),
    ('Fuel', 'expense', '#f97316', 'Fuel'),
    ('Shopping', 'expense', '#ec4899', 'ShoppingBag'),
    ('Entertainment', 'expense', '#a855f7', 'Clapperboard'),
    ('Health & Medical', 'expense', '#ef4444', 'HeartPulse'),
    ('Personal Care', 'expense', '#14b8a6', 'Sparkles'),
    # Housing, bills & utilities
    ('Housing & Bills', 'expense', '#8b5cf6', 'Home'),
    ('Electricity Bill', 'expense', '#eab308', 'Zap'),
    ('Water Bill', 'expense', '#06b6d4', 'Droplets'),
    ('Gas Bill', 'expense', '#fb7185', 'Flame'),
    ('Internet & Mobile', 'expense', '#3b82f6', 'Wifi'),
    ('Rent', 'expense', '#6366f1', 'Building2'),
    # EMI & loans
    ('Vehicle EMI', 'expense', '#0ea5e9', 'Bike'),
    ('Home Appliance EMI', 'expense', '#f97316', 'Refrigerator'),
    ('Electronics EMI', 'expense', '#8b5cf6', 'Tv'),
    ('Loan Repayment', 'expense', '#dc2626', 'Landmark'),
    ('Insurance', 'expense', '#059669', 'ShieldCheck'),
    # Travel (each ticket type separate)
    ('Travel - Flight Ticket', 'expense', '#0284c7', 'Plane'),
    ('Travel - Train Ticket', 'expense', '#65a30d', 'TrainFront'),
    ('Travel - Bus Ticket', 'expense', '#d97706', 'Bus'),
    ('Travel - Cab & Taxi', 'expense', '#ca8a04', 'TaxiFront'),
    ('Travel - Hotel Stay', 'expense', '#7c3aed', 'BedDouble'),
    # Business
    ('Business - Office Rent', 'expense', '#334155', 'Building'),
    ('Business - Supplies', 'expense', '#78716c', 'Package'),
    ('Business - Marketing', 'expense', '#db2777', 'Megaphone'),
    ('Business - Staff Salary', 'expense', '#475569', 'Users'),
    ('Business - Travel', 'expense', '#2563eb', 'Briefcase'),
    # Freelancer / professional
    ('Freelancer - Software & Subscriptions', 'expense', '#0891b2', 'AppWindow'),
    ('Freelancer - Home Office', 'expense', '#0d9488', 'Laptop'),
    ('Freelancer - Client Travel', 'expense', '#0284c7', 'Plane'),
    # Student / education
    ('Education & Fees', 'expense', '#4f46e5', 'GraduationCap'),
    ('Books & Stationery', 'expense', '#9333ea', 'BookOpen'),
    ('Courses & Training', 'expense', '#16a34a', 'MonitorPlay'),
    # Income
    ('Salary', 'income', '#10b981', 'Briefcase'),
    ('Freelance Income', 'income', '#0ea5e9', 'Laptop'),
    ('Business Revenue', 'income', '#059669', 'Store'),
    ('Interest Income', 'income', '#65a30d', 'PiggyBank'),
    ('Rental Income', 'income', '#0891b2', 'KeyRound'),
    ('Other Income', 'income', '#6b7280', 'PlusCircle'),
]


async def ensure_starter_categories(db) -> None:
    """Backfill any missing starter categories for existing users (idempotent)."""
    from app.models.user import User as _User

    user_ids = (await db.scalars(select(_User.id))).all()
    for user_id in user_ids:
        existing = {
            (c.name, c.type)
            for c in (
                await db.scalars(select(Category).where(Category.user_id == user_id))
            ).all()
        }
        missing = [
            Category(user_id=user_id, name=name, type=cat_type, color=color, icon=icon)
            for (name, cat_type, color, icon) in DEFAULT_STARTER_CATEGORIES
            if (name, cat_type) not in existing
        ]
        if missing:
            db.add_all(missing)
    await db.commit()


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
