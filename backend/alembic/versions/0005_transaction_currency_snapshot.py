"""Add per-transaction currency snapshot (A3: no silent relabelling).

Revision ID: 0005_transaction_currency
Revises: 0004_backfill_starter_categories
Create Date: 2026-12-19
"""
import sqlalchemy as sa

from alembic import op

revision = '0005_transaction_currency'
down_revision = '0004_backfill_starter_categories'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column('expenses', sa.Column('currency', sa.String(length=3), server_default='USD', nullable=False))
    op.add_column('income', sa.Column('currency', sa.String(length=3), server_default='USD', nullable=False))
    # Backfill each existing row with its owner's profile currency at upgrade time
    bind = op.get_bind()
    users = bind.execute(sa.text('SELECT id, currency FROM users')).all()
    for user_id, currency in users:
        code = (currency or 'USD')[:3].upper()
        bind.execute(
            sa.text('UPDATE expenses SET currency = :c WHERE user_id = :u'), {'c': code, 'u': user_id}
        )
        bind.execute(
            sa.text('UPDATE income SET currency = :c WHERE user_id = :u'), {'c': code, 'u': user_id}
        )


def downgrade() -> None:
    op.drop_column('income', 'currency')
    op.drop_column('expenses', 'currency')
