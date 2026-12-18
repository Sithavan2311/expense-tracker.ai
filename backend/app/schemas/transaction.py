from datetime import date, datetime
from decimal import Decimal
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, PlainSerializer, field_validator

from app.schemas.category import CategoryResponse

MAX_AMOUNT = Decimal('999999999.99')
MIN_DATE = date(2000, 1, 1)

JsonFloat = Annotated[Decimal, PlainSerializer(lambda v: float(v), return_type=float)]


def _validate_tx_amount(value: Decimal) -> Decimal:
    if value <= Decimal('0'):
        raise ValueError('Amount must be greater than zero.')
    if value > MAX_AMOUNT:
        raise ValueError(f'Amount cannot exceed {MAX_AMOUNT}.')
    return value


def _validate_tx_date(value: date) -> date:
    if value < MIN_DATE:
        raise ValueError('Date must be year 2000 or later.')
    if value > date.today():
        raise ValueError('Date cannot be in the future.')
    return value


class ExpenseBase(BaseModel):
    category_id: str = Field(..., min_length=1, max_length=36)
    amount: Decimal = Field(..., gt=0, max_digits=12, decimal_places=2)
    description: str = Field(default='', max_length=255)
    expense_date: date

    @field_validator('amount')
    @classmethod
    def check_amount(cls, value: Decimal) -> Decimal:
        return _validate_tx_amount(value)

    @field_validator('expense_date')
    @classmethod
    def check_date(cls, value: date) -> date:
        return _validate_tx_date(value)

    @field_validator('description')
    @classmethod
    def clean_description(cls, value: str) -> str:
        return value.strip()


class ExpenseCreate(ExpenseBase):
    pass


class ExpenseUpdate(ExpenseBase):
    pass


class ExpenseResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    user_id: str
    category_id: str
    amount: JsonFloat
    description: str
    expense_date: date
    category: CategoryResponse | None = None
    created_at: datetime
    updated_at: datetime


class PaginatedExpensesResponse(BaseModel):
    items: list[ExpenseResponse]
    total: int
    page: int
    page_size: int
    total_pages: int


class IncomeBase(BaseModel):
    category_id: str = Field(..., min_length=1, max_length=36)
    amount: Decimal = Field(..., gt=0, max_digits=12, decimal_places=2)
    source: str = Field(..., min_length=1, max_length=100)
    description: str = Field(default='', max_length=255)
    income_date: date

    @field_validator('amount')
    @classmethod
    def check_amount(cls, value: Decimal) -> Decimal:
        return _validate_tx_amount(value)

    @field_validator('income_date')
    @classmethod
    def check_date(cls, value: date) -> date:
        return _validate_tx_date(value)

    @field_validator('source')
    @classmethod
    def clean_source(cls, value: str) -> str:
        trimmed = value.strip()
        if not trimmed:
            raise ValueError('Income source is required.')
        return trimmed

    @field_validator('description')
    @classmethod
    def clean_description(cls, value: str) -> str:
        return value.strip()


class IncomeCreate(IncomeBase):
    pass


class IncomeUpdate(IncomeBase):
    pass


class IncomeResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    user_id: str
    category_id: str
    amount: JsonFloat
    source: str
    description: str
    income_date: date
    category: CategoryResponse | None = None
    created_at: datetime
    updated_at: datetime


class PaginatedIncomeResponse(BaseModel):
    items: list[IncomeResponse]
    total: int
    page: int
    page_size: int
    total_pages: int
