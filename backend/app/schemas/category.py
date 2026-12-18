from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

CategoryType = Literal['expense', 'income']


class CategoryCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=50)
    type: CategoryType
    color: str = Field(default='#6366f1', pattern=r'^#[0-9A-Fa-f]{6}$')
    icon: str = Field(default='Tag', min_length=1, max_length=30)

    @field_validator('name')
    @classmethod
    def clean_name(cls, value: str) -> str:
        trimmed = value.strip()
        if len(trimmed) < 2:
            raise ValueError('Category name must be at least 2 characters.')
        return trimmed


class CategoryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    user_id: str
    name: str
    type: str
    color: str
    icon: str
    created_at: datetime
    updated_at: datetime
