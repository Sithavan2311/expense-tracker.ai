"""Add merchant columns and expense_splits table (split-expense feature).

Revision ID: 0003_merchant_and_splits
Revises: 0002_password_reset_tokens
Create Date: 2026-12-18
"""
import sqlalchemy as sa

from alembic import op

revision = '0003_merchant_and_splits'
down_revision = '0002_password_reset_tokens'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column('expenses', sa.Column('merchant', sa.String(length=255), server_default='', nullable=False))
    op.add_column('income', sa.Column('merchant', sa.String(length=255), server_default='', nullable=False))
    op.create_table(
        'expense_splits',
        sa.Column('id', sa.String(length=36), nullable=False),
        sa.Column('expense_id', sa.String(length=36), nullable=False),
        sa.Column('person_name', sa.String(length=100), nullable=False),
        sa.Column('amount', sa.Numeric(precision=12, scale=2), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint('amount > 0', name='ck_expense_splits_amount_positive'),
        sa.ForeignKeyConstraint(['expense_id'], ['expenses.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index('ix_expense_splits_expense_id', 'expense_splits', ['expense_id'], unique=False)


def downgrade() -> None:
    op.drop_index('ix_expense_splits_expense_id', table_name='expense_splits')
    op.drop_table('expense_splits')
    op.drop_column('income', 'merchant')
    op.drop_column('expenses', 'merchant')
