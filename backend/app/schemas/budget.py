from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.schemas.category import CategoryResponse
from app.schemas.transaction import JsonFloat, _validate_tx_amount


class BudgetUpsert(BaseModel):
    category_id: str | None = Field(default=None, max_length=36)
    month: str = Field(..., pattern=r'^\d{4}-(0[1-9]|1[0-2])$')
    amount: Decimal = Field(..., gt=0, max_digits=12, decimal_places=2)

    @field_validator('amount')
    @classmethod
    def check_amount(cls, value: Decimal) -> Decimal:
        return _validate_tx_amount(value)


class BudgetResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    user_id: str
    category_id: str | None
    month: str
    amount: JsonFloat
    category: CategoryResponse | None = None
    spent: float
    remaining: float
    percentage: float
    is_exceeded: bool
    created_at: datetime
    updated_at: datetime
