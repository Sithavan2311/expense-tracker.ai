import uuid

from sqlalchemy import Boolean, CheckConstraint, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin


class User(Base, TimestampMixin):
    __tablename__ = 'users'
    __table_args__ = (
        CheckConstraint(
            'monthly_budget_alert_pct >= 10 AND monthly_budget_alert_pct <= 100',
            name='ck_users_alert_pct_range',
        ),
    )

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    full_name: Mapped[str] = mapped_column(String(100), nullable=False)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    currency: Mapped[str] = mapped_column(String(10), default='USD', nullable=False)
    monthly_budget_alert_pct: Mapped[int] = mapped_column(Integer, default=80, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    categories = relationship('Category', back_populates='user', cascade='all, delete-orphan')
    expenses = relationship('Expense', back_populates='user', cascade='all, delete-orphan')
    incomes = relationship('Income', back_populates='user', cascade='all, delete-orphan')
    budgets = relationship('Budget', back_populates='user', cascade='all, delete-orphan')
    notifications = relationship(
        'Notification', back_populates='user', cascade='all, delete-orphan'
    )
    password_reset_tokens = relationship(
        'PasswordResetToken', back_populates='user', cascade='all, delete-orphan'
    )
