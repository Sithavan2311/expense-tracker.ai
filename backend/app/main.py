from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from app import models as _models  # noqa: F401 — register all ORM models on Base.metadata
from app.api.v1 import api_router
from app.core.config import get_settings
from app.core.limiter import limiter
from app.core.logging import logger, setup_logging
from app.db.base import Base
from app.db.session import engine, get_db

MAX_REQUEST_BODY_BYTES = 1_048_576  # 1 MB max payload limit

settings = get_settings()
setup_logging(settings.DEBUG)


def _run_migrations() -> None:
    """Apply alembic migrations (sync, in a thread) so schema is current
    even if the platform start command only launches gunicorn."""
    from pathlib import Path

    from alembic.config import Config

    from alembic import command

    backend_root = Path(__file__).resolve().parents[1]
    cfg = Config(str(backend_root / 'alembic.ini'))
    cfg.set_main_option('script_location', str(backend_root / 'alembic'))
    command.upgrade(cfg, 'head')


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    # 1) Migrations first (adds new columns/tables to existing DBs).
    # 2) Safety net: create any missing tables on startup (e.g. fresh DB
    #    where the platform start command skipped alembic).
    # 3) Backfill starter categories for users registered before new packs.
    try:
        import anyio

        await anyio.to_thread.run_sync(_run_migrations)
    except Exception as exc:  # noqa: BLE001 — fall through to create_all
        logger.warning('Startup migration skipped: %s', type(exc).__name__)
    try:
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
        from app.db.session import AsyncSessionLocal
        from app.repositories.user_repository import ensure_starter_categories

        async with AsyncSessionLocal() as session:
            await ensure_starter_categories(session)
    except Exception as exc:  # noqa: BLE001 — never block startup on this check
        logger.warning('Startup table check skipped: %s', type(exc).__name__)
    yield


app = FastAPI(
    title=settings.APP_NAME,
    version='1.2.0',
    description='Expense Tracker REST API (Async + Rate Limited + Hardened)',
    docs_url='/docs',
    redoc_url='/redoc',
    lifespan=lifespan,
)

app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=['GET', 'POST', 'PUT', 'PATCH', 'DELETE', 'OPTIONS'],
    allow_headers=['Authorization', 'Content-Type'],
)


@app.middleware('http')
async def security_and_size_limit_middleware(request: Request, call_next):
    content_length = request.headers.get('content-length')
    if content_length is not None:
        try:
            if int(content_length) > MAX_REQUEST_BODY_BYTES:
                return JSONResponse(
                    status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                    content={'detail': 'Request body exceeds the 1 MB limit.'},
                )
        except ValueError:
            return JSONResponse(
                status_code=status.HTTP_400_BAD_REQUEST,
                content={'detail': 'Invalid Content-Length header.'},
            )

    if request.method in ('POST', 'PUT', 'PATCH'):
        body = await request.body()
        if len(body) > MAX_REQUEST_BODY_BYTES:
            return JSONResponse(
                status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                content={'detail': 'Request body exceeds the 1 MB limit.'},
            )

    response = await call_next(request)
    response.headers['X-Content-Type-Options'] = 'nosniff'
    response.headers['X-Frame-Options'] = 'DENY'
    response.headers['Referrer-Policy'] = 'strict-origin-when-cross-origin'
    if request.url.path.startswith('/api/v1/auth'):
        response.headers['Cache-Control'] = 'no-store'
    return response


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    logger.exception('Unhandled server error on %s %s', request.method, request.url.path)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={'detail': 'An unexpected internal error occurred.'},
    )


@app.get('/health', tags=['Health'])
async def health_check(db: AsyncSession = Depends(get_db)) -> JSONResponse:
    try:
        await db.execute(text('SELECT 1'))
        return JSONResponse(
            status_code=status.HTTP_200_OK,
            content={'status': 'ok', 'service': settings.APP_NAME, 'database': 'connected'},
        )
    except (SQLAlchemyError, RuntimeError, OSError) as exc:
        logger.error('Health check failed on DB probe: %s', type(exc).__name__)
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={'status': 'error', 'service': settings.APP_NAME, 'database': 'unreachable'},
        )


app.include_router(api_router, prefix='/api/v1')
