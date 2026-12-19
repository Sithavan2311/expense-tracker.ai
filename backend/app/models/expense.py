import uuid
from datetime import date
from decimal import Decimal

from sqlalchemy import CheckConstraint, Date, ForeignKey, Index, Numeric, String, func, select
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin
from app.models.expense_split import ExpenseSplit


class Expense(Base, TimestampMixin):
    __tablename__ = 'expenses'
    __table_args__ = (
        CheckConstraint('amount > 0', name='ck_expenses_amount_positive'),
        Index('ix_expenses_user_date', 'user_id', 'expense_date'),
        Index('ix_expenses_user_category', 'user_id', 'category_id'),
    )

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey('users.id', ondelete='CASCADE'), nullable=False
    )
    category_id: Mapped[str] = mapped_column(
        String(36), ForeignKey('categories.id', ondelete='RESTRICT'), nullable=False
    )
    amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    currency: Mapped[str] = mapped_column(String(3), default='USD', nullable=False)
    merchant: Mapped[str] = mapped_column(String(255), default='', nullable=False)
    description: Mapped[str] = mapped_column(String(255), default='', nullable=False)
    expense_date: Mapped[date] = mapped_column(Date, nullable=False)

    user = relationship('User', back_populates='expenses')
    category = relationship('Category', back_populates='expenses')
    splits = relationship(
        'ExpenseSplit',
        back_populates='expense',
        cascade='all, delete-orphan',
        order_by='ExpenseSplit.created_at',
    )

    @property
    def your_share_amount(self) -> Decimal:
        """Expense amount minus other people's split shares (splits must be loaded)."""
        shared = sum((Decimal(str(s.amount)) for s in self.splits), Decimal('0'))
        return Decimal(str(self.amount)) - shared


def your_share_expr():
    """SQL expression for (amount - sum of split shares) for aggregates/reports."""
    shared = (
        select(func.coalesce(func.sum(ExpenseSplit.amount), 0))
        .where(ExpenseSplit.expense_id == Expense.id)
        .correlate(Expense)
        .scalar_subquery()
    )
    return Expense.amount - shared
