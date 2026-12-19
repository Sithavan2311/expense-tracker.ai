from datetime import UTC, datetime

from fastapi import HTTPException, status
from jwt import InvalidTokenError
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.cache import cache
from app.core.config import get_settings
from app.core.logging import logger
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    generate_reset_token,
    hash_password,
    hash_reset_token,
    verify_password,
)
from app.models.user import User
from app.repositories.user_repository import UserRepository
from app.schemas.user import (
    AuthResponse,
    ForgotPasswordRequest,
    ForgotPasswordResponse,
    ResetPasswordRequest,
    UserLogin,
    UserRegister,
    UserResponse,
    UserUpdate,
)
from app.services.email_service import EmailService


class AuthService:
    """Async business logic for auth, refresh rotation, logout revocation, and password reset."""

    def __init__(self, db: AsyncSession):
        self.repo = UserRepository(db)
        self.db = db

    def _issue_auth_response(self, user: User) -> AuthResponse:
        return AuthResponse(
            access_token=create_access_token(user.id),
            refresh_token=create_refresh_token(user.id),
            user=UserResponse.model_validate(user),
        )

    async def register(self, payload: UserRegister) -> AuthResponse:
        existing = await self.repo.get_by_email(payload.email)
        if existing is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail='An account with this email already exists.',
            )

        password_hash = hash_password(payload.password)
        try:
            user = await self.repo.create_with_default_categories(
                full_name=payload.full_name,
                email=payload.email,
                password_hash=password_hash,
            )
        except IntegrityError as exc:
            await self.db.rollback()
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail='An account with this email already exists.',
            ) from exc

        logger.info('Registered new user id=%s', user.id)
        return self._issue_auth_response(user)

    async def login(self, payload: UserLogin) -> AuthResponse:
        user = await self.repo.get_by_email(payload.email)
        if user is None or not verify_password(payload.password, user.password_hash):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail='Invalid email or password.',
            )
        if not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail='User account is inactive.',
            )

        logger.info('User logged in id=%s', user.id)
        return self._issue_auth_response(user)

    async def refresh(self, refresh_token: str) -> AuthResponse:
        try:
            payload = decode_token(refresh_token, expected_type='refresh')
        except InvalidTokenError as exc:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail='Invalid or expired refresh token.',
            ) from exc

        jti = str(payload['jti'])
        if await cache.is_token_revoked(jti):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail='Refresh token has been revoked.',
            )

        user = await self.repo.get_by_id(str(payload['sub']))
        if user is None or not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail='Authenticated user account not found or inactive.',
            )

        exp = int(payload.get('exp', 0))
        ttl = max(1, exp - int(datetime.now(UTC).timestamp()))
        await cache.revoke_token(jti, ttl_seconds=ttl)
        return self._issue_auth_response(user)

    async def logout(self, access_payload: dict, refresh_token: str | None = None) -> dict[str, bool]:
        now_ts = int(datetime.now(UTC).timestamp())
        access_jti = str(access_payload['jti'])
        access_ttl = max(1, int(access_payload.get('exp', 0)) - now_ts)
        await cache.revoke_token(access_jti, ttl_seconds=access_ttl)

        if refresh_token:
            try:
                ref_payload = decode_token(refresh_token, expected_type='refresh')
                ref_ttl = max(1, int(ref_payload.get('exp', 0)) - now_ts)
                await cache.revoke_token(str(ref_payload['jti']), ttl_seconds=ref_ttl)
            except InvalidTokenError:
                pass

        await cache.delete(f"user_active:{access_payload['sub']}")
        return {'logged_out': True}

    async def forgot_password(self, payload: ForgotPasswordRequest) -> ForgotPasswordResponse:
        # Identical generic message prevents account enumeration
        generic_msg = (
            'If an account with that email exists, a password reset link has been issued.'
        )
        user = await self.repo.get_by_email(payload.email)
        if user is None or not user.is_active:
            return ForgotPasswordResponse(message=generic_msg, dev_reset_token=None)

        raw_token = generate_reset_token()
        token_hash = hash_reset_token(raw_token)
        await self.repo.create_password_reset_token(
            user_id=user.id,
            token_hash=token_hash,
            ttl_minutes=15,
        )
        logger.info('Issued password reset token for user id=%s', user.id)

        settings = get_settings()
        if not settings.SMTP_HOST.strip():
            logger.warning(
                'Password reset requested but SMTP_HOST is not configured; '
                'reset email cannot be delivered.'
            )
        if settings.SMTP_HOST.strip():
            await EmailService.send_password_reset_email(
                to_email=user.email,
                full_name=user.full_name,
                reset_token=raw_token,
            )

        return ForgotPasswordResponse(
            message=generic_msg,
            dev_reset_token=raw_token if settings.APP_ENV.lower() == 'development' else None,
        )

    async def reset_password(self, payload: ResetPasswordRequest) -> dict[str, bool]:
        token_hash = hash_reset_token(payload.token)
        record = await self.repo.get_reset_token_by_hash(token_hash)
        if record is None or record.used_at is not None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail='Invalid or already used password reset token.',
            )

        expires_at = record.expires_at
        if expires_at.tzinfo is None:
            expires_at = expires_at.replace(tzinfo=UTC)
        if expires_at <= datetime.now(UTC):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail='Password reset token has expired.',
            )

        user = await self.repo.get_by_id(record.user_id)
        if user is None or not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail='Account is unavailable.',
            )

        new_hash = hash_password(payload.new_password)
        await self.repo.consume_reset_and_update_password(
            reset_record=record,
            user=user,
            new_password_hash=new_hash,
        )
        logger.info('Password reset completed for user id=%s', user.id)
        # Non-secret status flag
        return {'password_reset': True}  # nosec B105

    async def update_profile(self, current_user: User, payload: UserUpdate) -> UserResponse:
        updated = await self.repo.update(
            current_user,
            full_name=payload.full_name,
            currency=payload.currency,
            monthly_budget_alert_pct=payload.monthly_budget_alert_pct,
        )
        await cache.delete(f'user_active:{updated.id}')
        await cache.delete_prefix(f'ai:{updated.id}')
        logger.info('Updated profile/settings for user id=%s', updated.id)
        return UserResponse.model_validate(updated)
