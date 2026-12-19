"""Backfill starter-category packs for users registered before they existed.

Revision ID: 0004_backfill_starter_categories
Revises: 0003_merchant_and_splits
Create Date: 2026-12-19
"""

import uuid
from datetime import UTC, datetime

import sqlalchemy as sa

from alembic import op

revision = '0004_backfill_starter_categories'
down_revision = '0003_merchant_and_splits'
branch_labels = None
depends_on = None

STARTER_CATEGORIES = [('Food & Dining', 'expense', '#f43f5e', 'Utensils'), ('Groceries', 'expense', '#22c55e', 'ShoppingBasket'), ('Transport', 'expense', '#f59e0b', 'Car'), ('Fuel', 'expense', '#f97316', 'Fuel'), ('Shopping', 'expense', '#ec4899', 'ShoppingBag'), ('Entertainment', 'expense', '#a855f7', 'Clapperboard'), ('Health & Medical', 'expense', '#ef4444', 'HeartPulse'), ('Personal Care', 'expense', '#14b8a6', 'Sparkles'), ('Housing & Bills', 'expense', '#8b5cf6', 'Home'), ('Electricity Bill', 'expense', '#eab308', 'Zap'), ('Water Bill', 'expense', '#06b6d4', 'Droplets'), ('Gas Bill', 'expense', '#fb7185', 'Flame'), ('Internet & Mobile', 'expense', '#3b82f6', 'Wifi'), ('Rent', 'expense', '#6366f1', 'Building2'), ('Vehicle EMI', 'expense', '#0ea5e9', 'Bike'), ('Home Appliance EMI', 'expense', '#f97316', 'Refrigerator'), ('Electronics EMI', 'expense', '#8b5cf6', 'Tv'), ('Loan Repayment', 'expense', '#dc2626', 'Landmark'), ('Insurance', 'expense', '#059669', 'ShieldCheck'), ('Travel - Flight Ticket', 'expense', '#0284c7', 'Plane'), ('Travel - Train Ticket', 'expense', '#65a30d', 'TrainFront'), ('Travel - Bus Ticket', 'expense', '#d97706', 'Bus'), ('Travel - Cab & Taxi', 'expense', '#ca8a04', 'TaxiFront'), ('Travel - Hotel Stay', 'expense', '#7c3aed', 'BedDouble'), ('Business - Office Rent', 'expense', '#334155', 'Building'), ('Business - Supplies', 'expense', '#78716c', 'Package'), ('Business - Marketing', 'expense', '#db2777', 'Megaphone'), ('Business - Staff Salary', 'expense', '#475569', 'Users'), ('Business - Travel', 'expense', '#2563eb', 'Briefcase'), ('Freelancer - Software & Subscriptions', 'expense', '#0891b2', 'AppWindow'), ('Freelancer - Home Office', 'expense', '#0d9488', 'Laptop'), ('Freelancer - Client Travel', 'expense', '#0284c7', 'Plane'), ('Education & Fees', 'expense', '#4f46e5', 'GraduationCap'), ('Books & Stationery', 'expense', '#9333ea', 'BookOpen'), ('Courses & Training', 'expense', '#16a34a', 'MonitorPlay'), ('Salary', 'income', '#10b981', 'Briefcase'), ('Freelance Income', 'income', '#0ea5e9', 'Laptop'), ('Business Revenue', 'income', '#059669', 'Store'), ('Interest Income', 'income', '#65a30d', 'PiggyBank'), ('Rental Income', 'income', '#0891b2', 'KeyRound'), ('Other Income', 'income', '#6b7280', 'PlusCircle')]


def upgrade() -> None:
    bind = op.get_bind()
    now = datetime.now(UTC)
    user_ids = bind.execute(sa.text('SELECT id FROM users')).scalars().all()
    for user_id in user_ids:
        existing = {
            (row[0], row[1])
            for row in bind.execute(
                sa.text('SELECT name, type FROM categories WHERE user_id = :u'),
                {'u': user_id},
            )
        }
        for name, cat_type, color, icon in STARTER_CATEGORIES:
            if (name, cat_type) in existing:
                continue
            bind.execute(
                sa.text(
                    'INSERT INTO categories '
                    '(id, user_id, name, type, color, icon, created_at, updated_at) '
                    'VALUES (:id, :u, :name, :type, :color, :icon, :now, :now)'
                ),
                {
                    'id': str(uuid.uuid4()),
                    'u': user_id,
                    'name': name,
                    'type': cat_type,
                    'color': color,
                    'icon': icon,
                    'now': now,
                },
            )


def downgrade() -> None:
    bind = op.get_bind()
    names = [c[0] for c in STARTER_CATEGORIES]
    bind.execute(
        sa.text(
            'DELETE FROM categories WHERE name IN :names '
            'AND NOT EXISTS (SELECT 1 FROM expenses e WHERE e.category_id = categories.id) '
            'AND NOT EXISTS (SELECT 1 FROM income i WHERE i.category_id = categories.id)'
        ).bindparams(sa.bindparam('names', expanding=True)),
        {'names': names},
    )
