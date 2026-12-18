import uuid
from decimal import Decimal

from sqlalchemy import CheckConstraint, ForeignKey, Index, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin


class ExpenseSplit(Base, TimestampMixin):
    """One person's share of a split expense (amount owed by that person)."""

    __tablename__ = 'expense_splits'
    __table_args__ = (
        CheckConstraint('amount > 0', name='ck_expense_splits_amount_positive'),
        Index('ix_expense_splits_expense_id', 'expense_id'),
    )

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    expense_id: Mapped[str] = mapped_column(
        String(36), ForeignKey('expenses.id', ondelete='CASCADE'), nullable=False
    )
    person_name: Mapped[str] = mapped_column(String(100), nullable=False)
    amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)

    expense = relationship('Expense', back_populates='splits')
