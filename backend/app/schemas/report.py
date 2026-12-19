from datetime import date

from pydantic import BaseModel


class MonthlySeriesPoint(BaseModel):
    month: str
    income: float
    expenses: float


class CategoryBreakdownPoint(BaseModel):
    name: str
    value: float
    color: str


class RecentTransactionItem(BaseModel):
    id: str
    kind: str
    title: str
    category: str
    amount: float
    currency: str = 'USD'
    date: date


class DashboardSummaryResponse(BaseModel):
    total_income: float
    total_expenses: float
    balance: float
    transaction_count: int
    unread_notifications: int
    monthly_series: list[MonthlySeriesPoint]
    category_breakdown: list[CategoryBreakdownPoint]
    recent_transactions: list[RecentTransactionItem]


class ReportTransactionItem(BaseModel):
    id: str
    type: str
    date: date
    category_name: str
    category_color: str
    description: str
    amount: float
    currency: str = 'USD'


class TransactionReportResponse(BaseModel):
    total_income: float
    total_expenses: float
    net_savings: float
    items: list[ReportTransactionItem]
    total: int = 0
    page: int = 1
    page_size: int = 100
    total_pages: int = 1
