from fastapi import APIRouter, Body, Depends, HTTPException, Request, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_token_payload
from app.core.config import get_settings
from app.core.limiter import limiter
from app.db.session import get_db
from app.schemas.user import (
    AuthResponse,
    ForgotPasswordRequest,
    ForgotPasswordResponse,
    RefreshTokenRequest,
    ResetPasswordRequest,
    UserLogin,
    UserRegister,
)
from app.services.auth_service import AuthService

router = APIRouter(prefix='/auth', tags=['Authentication'])

REFRESH_COOKIE_NAME = 'et_refresh_token'


def _set_refresh_cookie(response: Response, refresh_token: str) -> None:
    settings = get_settings()
    is_prod = settings.APP_ENV.lower() == 'production'
    response.set_cookie(
        key=REFRESH_COOKIE_NAME,
        value=refresh_token,
        httponly=True,
        secure=is_prod,
        samesite='lax',
        path='/api/v1/auth',
        max_age=settings.REFRESH_TOKEN_EXPIRE_DAYS * 86400,
    )


def _clear_refresh_cookie(response: Response) -> None:
    response.delete_cookie(key=REFRESH_COOKIE_NAME, path='/api/v1/auth')


def _verify_cookie_origin(request: Request) -> None:
    """Defense-in-depth CSRF check when refresh token arrives via cookie."""
    origin = request.headers.get('origin')
    if origin:
        allowed = get_settings().cors_origin_list
        if origin not in allowed:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail='Untrusted request origin.',
            )


@router.post(
    '/register',
    response_model=AuthResponse,
    status_code=status.HTTP_201_CREATED,
    summary='Register a new user account',
)
@limiter.limit('10/minute')
async def register_user(
    request: Request,
    response: Response,
    payload: UserRegister,
    db: AsyncSession = Depends(get_db),
) -> AuthResponse:
    auth_res = await AuthService(db).register(payload)
    _set_refresh_cookie(response, auth_res.refresh_token)
    return auth_res


@router.post(
    '/login',
    response_model=AuthResponse,
    status_code=status.HTTP_200_OK,
    summary='Authenticate user and issue JWT access + HttpOnly refresh cookie',
)
@limiter.limit('10/minute')
async def login_user(
    request: Request,
    response: Response,
    payload: UserLogin,
    db: AsyncSession = Depends(get_db),
) -> AuthResponse:
    auth_res = await AuthService(db).login(payload)
    _set_refresh_cookie(response, auth_res.refresh_token)
    return auth_res


@router.post(
    '/refresh',
    response_model=AuthResponse,
    status_code=status.HTTP_200_OK,
    summary='Rotate refresh token (from HttpOnly cookie or body) and issue new access token',
)
@limiter.limit('20/minute')
async def refresh_token(
    request: Request,
    response: Response,
    payload: RefreshTokenRequest | None = Body(default=None),
    db: AsyncSession = Depends(get_db),
) -> AuthResponse:
    cookie_token = request.cookies.get(REFRESH_COOKIE_NAME)
    explicit_token = payload.refresh_token if payload and payload.refresh_token else None
    if cookie_token and not explicit_token:
        _verify_cookie_origin(request)
    token_value = explicit_token or cookie_token
    if not token_value:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail='Refresh token missing.',
        )
    auth_res = await AuthService(db).refresh(token_value)
    _set_refresh_cookie(response, auth_res.refresh_token)
    return auth_res


@router.post(
    '/logout',
    status_code=status.HTTP_200_OK,
    summary='Revoke current access & refresh tokens and clear HttpOnly cookie',
)
async def logout_user(
    request: Request,
    response: Response,
    access_payload: dict = Depends(get_current_token_payload),
    body: RefreshTokenRequest | None = Body(default=None),
    db: AsyncSession = Depends(get_db),
) -> dict[str, bool]:
    cookie_token = request.cookies.get(REFRESH_COOKIE_NAME)
    token_value = cookie_token or (body.refresh_token if body else None)
    result = await AuthService(db).logout(access_payload, refresh_token=token_value)
    _clear_refresh_cookie(response)
    return result


@router.post(
    '/forgot-password',
    response_model=ForgotPasswordResponse,
    status_code=status.HTTP_200_OK,
    summary='Request a single-use password reset token (anti-enumeration safe)',
)
@limiter.limit('5/minute')
async def forgot_password(
    request: Request,
    payload: ForgotPasswordRequest,
    db: AsyncSession = Depends(get_db),
) -> ForgotPasswordResponse:
    return await AuthService(db).forgot_password(payload)


@router.post(
    '/reset-password',
    status_code=status.HTTP_200_OK,
    summary='Reset user password using a valid single-use reset token',
)
@limiter.limit('5/minute')
async def reset_password(
    request: Request,
    payload: ResetPasswordRequest,
    db: AsyncSession = Depends(get_db),
) -> dict[str, bool]:
    return await AuthService(db).reset_password(payload)
