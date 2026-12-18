from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

from app.core.security import validate_password_strength

AllowedCurrency = Literal[
    'USD', 'INR', 'EUR', 'GBP', 'AED', 'JPY', 'AUD', 'CAD', 'SGD', 'NZD',
    'CHF', 'CNY', 'HKD', 'SEK', 'NOK', 'DKK', 'PLN', 'THB', 'MYR', 'IDR',
    'PHP', 'ZAR', 'BRL', 'MXN', 'TRY', 'SAR', 'QAR', 'KWD', 'LKR', 'BDT',
    'NPR', 'PKR', 'KRW', 'VND',
]


class UserRegister(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=100)
    email: EmailStr
    password: str = Field(..., min_length=8, max_length=128)

    @field_validator('full_name')
    @classmethod
    def clean_name(cls, value: str) -> str:
        trimmed = value.strip()
        if len(trimmed) < 2:
            raise ValueError('Full name must be at least 2 characters.')
        return trimmed

    @field_validator('email')
    @classmethod
    def normalize_email(cls, value: EmailStr) -> str:
        return str(value).strip().lower()

    @field_validator('password')
    @classmethod
    def check_password_policy(cls, value: str) -> str:
        error = validate_password_strength(value)
        if error:
            raise ValueError(error)
        return value


class UserLogin(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=1, max_length=128)

    @field_validator('email')
    @classmethod
    def normalize_email(cls, value: EmailStr) -> str:
        return str(value).strip().lower()


class RefreshTokenRequest(BaseModel):
    refresh_token: str | None = Field(default=None, min_length=10)


class ForgotPasswordRequest(BaseModel):
    email: EmailStr

    @field_validator('email')
    @classmethod
    def normalize_email(cls, value: EmailStr) -> str:
        return str(value).strip().lower()


class ForgotPasswordResponse(BaseModel):
    message: str
    dev_reset_token: str | None = None


class ResetPasswordRequest(BaseModel):
    token: str = Field(..., min_length=16, max_length=256)
    new_password: str = Field(..., min_length=8, max_length=128)

    @field_validator('new_password')
    @classmethod
    def check_password_policy(cls, value: str) -> str:
        error = validate_password_strength(value)
        if error:
            raise ValueError(error)
        return value


class UserUpdate(BaseModel):
    full_name: str | None = Field(default=None, min_length=2, max_length=100)
    currency: AllowedCurrency | None = None
    monthly_budget_alert_pct: int | None = Field(default=None, ge=10, le=100)

    @field_validator('full_name')
    @classmethod
    def clean_name(cls, value: str | None) -> str | None:
        if value is None:
            return None
        trimmed = value.strip()
        if len(trimmed) < 2:
            raise ValueError('Full name must be at least 2 characters.')
        return trimmed


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    full_name: str
    email: EmailStr
    currency: str
    monthly_budget_alert_pct: int
    is_active: bool
    created_at: datetime
    updated_at: datetime


class AuthResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = 'bearer'
    user: UserResponse
