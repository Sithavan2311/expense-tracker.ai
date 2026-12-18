from datetime import date

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.report import DashboardSummaryResponse, TransactionReportResponse
from app.services.report_service import ReportService

router = APIRouter(prefix='/reports', tags=['Reports & Dashboard'])


@router.get('/dashboard', response_model=DashboardSummaryResponse, summary='Get dashboard KPIs and charts')
async def get_dashboard(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> DashboardSummaryResponse:
    return await ReportService(db).get_dashboard_summary(current_user)


@router.get('/transactions', response_model=TransactionReportResponse, summary='Get filtered paginated transaction report')
async def get_transactions_report(
    start_date: date | None = Query(default=None),
    end_date: date | None = Query(default=None),
    category_id: str = Query(default='', max_length=36),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=100, ge=1, le=500),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> TransactionReportResponse:
    return await ReportService(db).get_transaction_report(
        current_user,
        start_date=start_date,
        end_date=end_date,
        category_id=category_id,
        page=page,
        page_size=page_size,
    )
