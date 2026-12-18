import uuid

from sqlalchemy import CheckConstraint, ForeignKey, Index, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin


class Category(Base, TimestampMixin):
    __tablename__ = 'categories'
    __table_args__ = (
        CheckConstraint("type IN ('expense', 'income')", name='ck_categories_type'),
        UniqueConstraint('user_id', 'name', 'type', name='uq_categories_user_name_type'),
        Index('ix_categories_user_type', 'user_id', 'type'),
    )

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey('users.id', ondelete='CASCADE'), nullable=False
    )
    name: Mapped[str] = mapped_column(String(50), nullable=False)
    type: Mapped[str] = mapped_column(String(10), nullable=False)
    color: Mapped[str] = mapped_column(String(20), default='#6366f1', nullable=False)
    icon: Mapped[str] = mapped_column(String(30), default='Tag', nullable=False)

    user = relationship('User', back_populates='categories')
    expenses = relationship('Expense', back_populates='category')
    incomes = relationship('Income', back_populates='category')
    budgets = relationship('Budget', back_populates='category', cascade='all, delete-orphan')
