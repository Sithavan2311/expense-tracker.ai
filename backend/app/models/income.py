import uuid
from datetime import date
from decimal import Decimal

from sqlalchemy import CheckConstraint, Date, ForeignKey, Index, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin


class Income(Base, TimestampMixin):
    __tablename__ = 'income'
    __table_args__ = (
        CheckConstraint('amount > 0', name='ck_income_amount_positive'),
        Index('ix_income_user_date', 'user_id', 'income_date'),
        Index('ix_income_user_category', 'user_id', 'category_id'),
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
    source: Mapped[str] = mapped_column(String(100), nullable=False)
    merchant: Mapped[str] = mapped_column(String(255), default='', nullable=False)
    description: Mapped[str] = mapped_column(String(255), default='', nullable=False)
    income_date: Mapped[date] = mapped_column(Date, nullable=False)

    user = relationship('User', back_populates='incomes')
    category = relationship('Category', back_populates='incomes')
