from fastapi import APIRouter, Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.core.limiter import limiter
from app.db.session import get_db
from app.models.user import User
from app.schemas.ai import AiInsightsResponse, AiQuestionRequest
from app.services.ai_insights_service import AiInsightsService

router = APIRouter(prefix='/ai', tags=['AI Insights'])


@router.get(
    '/insights',
    response_model=AiInsightsResponse,
    summary='Get read-only AI spending summary, patterns, and budget suggestions',
)
@limiter.limit('20/minute')
async def get_ai_insights(
    request: Request,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> AiInsightsResponse:
    return await AiInsightsService(db).get_insights(current_user)


@router.post(
    '/ask',
    response_model=AiInsightsResponse,
    summary='Ask a natural-language financial question (read-only)',
)
@limiter.limit('20/minute')
async def ask_ai_insights(
    request: Request,
    payload: AiQuestionRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> AiInsightsResponse:
    return await AiInsightsService(db).get_insights(current_user, question=payload.question)
