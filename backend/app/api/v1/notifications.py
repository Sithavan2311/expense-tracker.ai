from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.notification import NotificationResponse
from app.services.notification_service import NotificationService

router = APIRouter(prefix='/notifications', tags=['Notifications'])


@router.get('', response_model=list[NotificationResponse], summary='List user notifications')
async def list_notifications(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[NotificationResponse]:
    return await NotificationService(db).list_notifications(current_user)


@router.patch('/{notification_id}/read', response_model=NotificationResponse, summary='Mark notification read')
async def mark_notification_read(
    notification_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> NotificationResponse:
    return await NotificationService(db).mark_read(current_user, notification_id)
