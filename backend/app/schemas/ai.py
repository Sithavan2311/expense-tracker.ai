from typing import Literal

from pydantic import BaseModel, Field, field_validator


class AiQuestionRequest(BaseModel):
    question: str = Field(..., min_length=3, max_length=300)

    @field_validator('question')
    @classmethod
    def clean_question(cls, value: str) -> str:
        trimmed = value.strip()
        if len(trimmed) < 3:
            raise ValueError('Question must be at least 3 characters.')
        return trimmed


class AiInsightsResponse(BaseModel):
    source: Literal['gemini-api', 'rule-based-fallback']
    summary: str = Field(..., min_length=5, max_length=600)
    patterns: list[str] = Field(default_factory=list, max_length=5)
    suggestions: list[str] = Field(default_factory=list, max_length=5)
    answer: str | None = Field(default=None, max_length=800)

    @field_validator('patterns', 'suggestions')
    @classmethod
    def validate_items(cls, items: list[str]) -> list[str]:
        cleaned = [str(item).strip()[:250] for item in items if str(item).strip()]
        return cleaned[:5]
