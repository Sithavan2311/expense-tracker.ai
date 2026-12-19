import math
from collections import defaultdict
from datetime import date
from decimal import Decimal

from fastapi import HTTPException, status
from sqlalchemy import extract, func, literal, select, union_all
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload, selectinload

from app.core.cache import cache
from app.models.category import Category
from app.models.expense import Expense, your_share_expr
from app.models.income import Income
from app.models.user import User
from app.repositories.notification_repository import NotificationRepository
from app.schemas.report import (
    CategoryBreakdownPoint,
    DashboardSummaryResponse,
    MonthlySeriesPoint,
    RecentTransactionItem,
    ReportTransactionItem,
    TransactionReportResponse,
)


class ReportService:
    """Async SQL-aggregated Dashboard summaries & paginated Financial Reports."""

    def __init__(self, db: AsyncSession):
        self.db = db
        self.notif_repo = NotificationRepository(db)

    async def get_dashboard_summary(self, user: User) -> DashboardSummaryResponse:
        cache_key = f'dashboard:{user.id}'
        cached = await cache.get_json(cache_key)
        if cached is not None:
            return DashboardSummaryResponse.model_validate(cached)

        # 1. SQL totals & counts (never loads full tables into Python RAM)
        inc_agg = (
            await self.db.execute(
                select(
                    func.coalesce(func.sum(Income.amount), 0),
                    func.count(Income.id),
                ).where(Income.user_id == user.id)
            )
        ).one()
        exp_agg = (
            await self.db.execute(
                select(
                    func.coalesce(func.sum(your_share_expr()), 0),
                    func.count(Expense.id),
                ).where(Expense.user_id == user.id)
            )
        ).one()

        total_income = Decimal(str(inc_agg[0] or 0))
        income_count = int(inc_agg[1] or 0)
        total_expenses = Decimal(str(exp_agg[0] or 0))
        expense_count = int(exp_agg[1] or 0)
        balance = total_income - total_expenses

        # 2. SQL monthly aggregation
        monthly_map: dict[str, dict[str, Decimal]] = defaultdict(
            lambda: {'income': Decimal('0.00'), 'expenses': Decimal('0.00')}
        )
        inc_monthly_rows = (
            await self.db.execute(
                select(
                    extract('year', Income.income_date),
                    extract('month', Income.income_date),
                    func.coalesce(func.sum(Income.amount), 0),
                )
                .where(Income.user_id == user.id)
                .group_by(
                    extract('year', Income.income_date),
                    extract('month', Income.income_date),
                )
            )
        ).all()
        for yr, mon, amt in inc_monthly_rows:
            key = f'{int(yr):04d}-{int(mon):02d}'
            monthly_map[key]['income'] += Decimal(str(amt))

        exp_monthly_rows = (
            await self.db.execute(
                select(
                    extract('year', Expense.expense_date),
                    extract('month', Expense.expense_date),
                    func.coalesce(func.sum(your_share_expr()), 0),
                )
                .where(Expense.user_id == user.id)
                .group_by(
                    extract('year', Expense.expense_date),
                    extract('month', Expense.expense_date),
                )
            )
        ).all()
        for yr, mon, amt in exp_monthly_rows:
            key = f'{int(yr):04d}-{int(mon):02d}'
            monthly_map[key]['expenses'] += Decimal(str(amt))

        monthly_series = [
            MonthlySeriesPoint(
                month=month,
                income=round(float(vals['income']), 2),
                expenses=round(float(vals['expenses']), 2),
            )
            for month, vals in sorted(monthly_map.items())
        ]

        # 3. SQL category breakdown
        cat_rows = (
            await self.db.execute(
                select(
                    Category.name,
                    Category.color,
                    func.coalesce(func.sum(your_share_expr()), 0),
                )
                .join(Category, Expense.category_id == Category.id)
                .where(Expense.user_id == user.id)
                .group_by(Category.id, Category.name, Category.color)
            )
        ).all()
        category_breakdown = [
            CategoryBreakdownPoint(
                name=name,
                value=round(float(total), 2),
                color=color,
            )
            for name, color, total in cat_rows
        ]

        # 4. Top 6 recent transactions via LIMIT 6 per table
        recent_expenses = list(
            (
                await self.db.scalars(
                    select(Expense)
                    .options(joinedload(Expense.category), selectinload(Expense.splits))
                    .where(Expense.user_id == user.id)
                    .order_by(Expense.expense_date.desc(), Expense.created_at.desc())
                    .limit(6)
                )
            ).all()
        )
        recent_incomes = list(
            (
                await self.db.scalars(
                    select(Income)
                    .options(joinedload(Income.category))
                    .where(Income.user_id == user.id)
                    .order_by(Income.income_date.desc(), Income.created_at.desc())
                    .limit(6)
                )
            ).all()
        )

        combined = [
            RecentTransactionItem(
                id=exp.id,
                kind='expense',
                title=exp.description or (exp.category.name if exp.category else 'Expense'),
                category=exp.category.name if exp.category else 'Expense',
                amount=round(float(exp.your_share_amount), 2),
                currency=exp.currency or user.currency,
                date=exp.expense_date,
            )
            for exp in recent_expenses
        ] + [
            RecentTransactionItem(
                id=inc.id,
                kind='income',
                title=inc.source or (inc.category.name if inc.category else 'Income'),
                category=inc.category.name if inc.category else 'Income',
                amount=round(float(inc.amount), 2),
                currency=inc.currency or user.currency,
                date=inc.income_date,
            )
            for inc in recent_incomes
        ]
        combined.sort(key=lambda item: item.date, reverse=True)

        summary = DashboardSummaryResponse(
            total_income=round(float(total_income), 2),
            total_expenses=round(float(total_expenses), 2),
            balance=round(float(balance), 2),
            transaction_count=expense_count + income_count,
            unread_notifications=await self.notif_repo.count_unread(user.id),
            monthly_series=monthly_series,
            category_breakdown=category_breakdown,
            recent_transactions=combined[:6],
        )
        await cache.set_json(cache_key, summary.model_dump(mode='json'), ttl_seconds=60)
        return summary

    async def get_transaction_report(
        self,
        user: User,
        *,
        start_date: date | None = None,
        end_date: date | None = None,
        category_id: str = '',
        page: int = 1,
        page_size: int = 100,
    ) -> TransactionReportResponse:
        if start_date and end_date and start_date > end_date:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail='Start date cannot be after end date.',
            )

        exp_filters = [Expense.user_id == user.id]
        inc_filters = [Income.user_id == user.id]
        if start_date:
            exp_filters.append(Expense.expense_date >= start_date)
            inc_filters.append(Income.income_date >= start_date)
        if end_date:
            exp_filters.append(Expense.expense_date <= end_date)
            inc_filters.append(Income.income_date <= end_date)
        if category_id:
            exp_filters.append(Expense.category_id == category_id)
            inc_filters.append(Income.category_id == category_id)

        # SQL totals across all matching rows
        inc_agg = (
            await self.db.execute(
                select(
                    func.coalesce(func.sum(Income.amount), 0),
                    func.count(Income.id),
                ).where(*inc_filters)
            )
        ).one()
        exp_agg = (
            await self.db.execute(
                select(
                    func.coalesce(func.sum(your_share_expr()), 0),
                    func.count(Expense.id),
                ).where(*exp_filters)
            )
        ).one()

        total_income = Decimal(str(inc_agg[0] or 0))
        total_expenses = Decimal(str(exp_agg[0] or 0))
        total_count = int(inc_agg[1] or 0) + int(exp_agg[1] or 0)
        total_pages = max(1, math.ceil(total_count / page_size))
        safe_page = min(max(1, page), total_pages)
        offset = (safe_page - 1) * page_size

        # Paginated UNION ALL query so reports never blow up memory
        exp_select = (
            select(
                Expense.id.label('id'),
                literal('expense').label('type'),
                Expense.expense_date.label('tx_date'),
                Category.name.label('category_name'),
                Category.color.label('category_color'),
                Expense.description.label('description'),
                your_share_expr().label('amount'),
                Expense.currency.label('currency'),
            )
            .join(Category, Expense.category_id == Category.id)
            .where(*exp_filters)
        )
        inc_select = (
            select(
                Income.id.label('id'),
                literal('income').label('type'),
                Income.income_date.label('tx_date'),
                Category.name.label('category_name'),
                Category.color.label('category_color'),
                func.coalesce(func.nullif(Income.source, ''), Income.description).label('description'),
                Income.amount.label('amount'),
                Income.currency.label('currency'),
            )
            .join(Category, Income.category_id == Category.id)
            .where(*inc_filters)
        )
        combined_sub = union_all(exp_select, inc_select).subquery()
        paged_rows = (
            await self.db.execute(
                select(combined_sub)
                .order_by(combined_sub.c.tx_date.desc(), combined_sub.c.id.desc())
                .offset(offset)
                .limit(page_size)
            )
        ).all()

        items = [
            ReportTransactionItem(
                id=row.id,
                type=row.type,
                date=row.tx_date,
                category_name=row.category_name or row.type.title(),
                category_color=row.category_color or '#6366f1',
                description=row.description or '—',
                amount=round(float(row.amount), 2),
                currency=row.currency or user.currency,
            )
            for row in paged_rows
        ]

        return TransactionReportResponse(
            total_income=round(float(total_income), 2),
            total_expenses=round(float(total_expenses), 2),
            net_savings=round(float(total_income - total_expenses), 2),
            items=items,
            total=total_count,
            page=safe_page,
            page_size=page_size,
            total_pages=total_pages,
        )
