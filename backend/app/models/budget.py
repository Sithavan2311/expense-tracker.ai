import uuid
from decimal import Decimal

from sqlalchemy import CheckConstraint, ForeignKey, Index, Numeric, String, UniqueConstraint, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin


class Budget(Base, TimestampMixin):
    __tablename__ = 'budgets'
    __table_args__ = (
        CheckConstraint('amount > 0', name='ck_budgets_amount_positive'),
        UniqueConstraint('user_id', 'category_id', 'month', name='uq_budgets_user_cat_month'),
        Index('ix_budgets_user_month', 'user_id', 'month'),
        Index(
            'uq_budgets_user_overall_month',
            'user_id',
            'month',
            unique=True,
            sqlite_where=text('category_id IS NULL'),
            postgresql_where=text('category_id IS NULL'),
        ),
    )

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey('users.id', ondelete='CASCADE'), nullable=False
    )
    category_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey('categories.id', ondelete='CASCADE'), nullable=True
    )
    month: Mapped[str] = mapped_column(String(7), nullable=False)
    amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)

    user = relationship('User', back_populates='budgets')
    category = relationship('Category', back_populates='budgets')
