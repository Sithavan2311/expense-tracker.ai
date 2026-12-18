from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.cache import cache
from app.models.user import User
from app.repositories.notification_repository import NotificationRepository
from app.schemas.notification import NotificationResponse


class NotificationService:
    """Async business logic for user notifications."""

    def __init__(self, db: AsyncSession):
        self.repo = NotificationRepository(db)

    async def list_notifications(self, user: User) -> list[NotificationResponse]:
        items = await self.repo.list_by_user(user.id)
        return [NotificationResponse.model_validate(item) for item in items]

    async def mark_read(self, user: User, notification_id: str) -> NotificationResponse:
        notification = await self.repo.get_by_id_for_user(notification_id, user.id)
        if notification is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail='Notification not found.',
            )
        updated = await self.repo.mark_read(notification)
        await cache.delete(f'dashboard:{user.id}')
        return NotificationResponse.model_validate(updated)
