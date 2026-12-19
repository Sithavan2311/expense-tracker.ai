from datetime import UTC, date, timedelta
from decimal import Decimal
from pathlib import Path

import pytest
from alembic.config import Config
from sqlalchemy import create_engine, inspect, select
from sqlalchemy.exc import IntegrityError

from alembic import command
from app.core.config import Settings
from app.core.security import create_access_token
from app.models.category import Category
from app.models.expense import Expense
from app.repositories.user_repository import DEFAULT_STARTER_CATEGORIES


def register_sample_user(client, email='sithavan@example.com', password='Password@123'):
    return client.post(
        '/api/v1/auth/register',
        json={
            'full_name': 'Sithavan Kumar',
            'email': email,
            'password': password,
        },
    )


class TestAuthAndUsers:
    @pytest.mark.asyncio
    async def test_tc_be_01_valid_registration_seeds_categories_and_hides_password(
        self, client, db_session
    ):
        res = register_sample_user(client)
        assert res.status_code == 201
        data = res.json()
        assert data['token_type'] == 'bearer'
        assert data['access_token']
        assert data['refresh_token']
        assert data['user']['email'] == 'sithavan@example.com'
        assert 'password_hash' not in data['user']
        assert 'password' not in data['user']

        cats = (
            await db_session.scalars(
                select(Category).where(Category.user_id == data['user']['id'])
            )
        ).all()
        assert len(cats) == len(DEFAULT_STARTER_CATEGORIES)

    def test_tc_be_02_valid_login(self, client):
        register_sample_user(client)
        res = client.post(
            '/api/v1/auth/login',
            json={'email': 'SITHAVAN@example.com', 'password': 'Password@123'},
        )
        assert res.status_code == 200
        assert res.json()['access_token']

    def test_tc_be_03_get_and_update_me(self, client):
        reg = register_sample_user(client).json()
        headers = {'Authorization': f"Bearer {reg['access_token']}"}

        me_res = client.get('/api/v1/users/me', headers=headers)
        assert me_res.status_code == 200
        assert me_res.json()['currency'] == 'USD'

        patch_res = client.patch(
            '/api/v1/users/me',
            headers=headers,
            json={'full_name': 'Sithavan K', 'currency': 'INR', 'monthly_budget_alert_pct': 75},
        )
        assert patch_res.status_code == 200
        updated = patch_res.json()
        assert updated['full_name'] == 'Sithavan K'
        assert updated['currency'] == 'INR'
        assert updated['monthly_budget_alert_pct'] == 75

    def test_tc_be_04_invalid_email_rejected(self, client):
        res = register_sample_user(client, email='not-an-email')
        assert res.status_code == 422

    def test_tc_be_05_duplicate_email_rejected(self, client):
        res1 = register_sample_user(client, email='dup@example.com')
        assert res1.status_code == 201
        res2 = register_sample_user(client, email='DUP@example.com')
        assert res2.status_code == 409

    @pytest.mark.parametrize(
        'weak_pw',
        ['short1!', 'alllowercase1!', 'ALLUPPERCASE1!', 'NoDigitsHere!', 'NoSymbol123'],
    )
    def test_tc_be_06_weak_password_rejected(self, client, weak_pw):
        res = register_sample_user(client, password=weak_pw)
        assert res.status_code == 422

    def test_tc_be_07_incorrect_password_rejected(self, client):
        register_sample_user(client)
        res = client.post(
            '/api/v1/auth/login',
            json={'email': 'sithavan@example.com', 'password': 'WrongPassword@1'},
        )
        assert res.status_code == 401

    def test_tc_be_08_invalid_currency_rejected(self, client):
        reg = register_sample_user(client).json()
        headers = {'Authorization': f"Bearer {reg['access_token']}"}
        res = client.patch('/api/v1/users/me', headers=headers, json={'currency': 'XYZ'})
        assert res.status_code == 422

    def test_tc_be_09_profile_boundaries(self, client):
        reg = register_sample_user(client).json()
        headers = {'Authorization': f"Bearer {reg['access_token']}"}

        assert (
            client.patch('/api/v1/users/me', headers=headers, json={'monthly_budget_alert_pct': 10}).status_code
            == 200
        )
        assert (
            client.patch('/api/v1/users/me', headers=headers, json={'monthly_budget_alert_pct': 100}).status_code
            == 200
        )
        assert (
            client.patch('/api/v1/users/me', headers=headers, json={'monthly_budget_alert_pct': 9}).status_code
            == 422
        )
        assert (
            client.patch('/api/v1/users/me', headers=headers, json={'monthly_budget_alert_pct': 101}).status_code
            == 422
        )

    @pytest.mark.asyncio
    async def test_tc_be_10_database_check_constraints_block_non_positive_expense(self, client, db_session):
        reg = register_sample_user(client).json()
        cat = await db_session.scalar(
            select(Category).where(
                Category.user_id == reg['user']['id'],
                Category.type == 'expense',
            )
        )
        bad_expense = Expense(
            user_id=reg['user']['id'],
            category_id=cat.id,
            amount=Decimal('0.00'),
            description='Boundary zero',
            expense_date=date.today(),
        )
        db_session.add(bad_expense)
        with pytest.raises(IntegrityError):
            await db_session.commit()
        await db_session.rollback()

    def test_tc_be_11_missing_token_rejected(self, client):
        res = client.get('/api/v1/users/me')
        assert res.status_code == 401

    def test_tc_be_12_invalid_expired_and_isolated_tokens(self, client):
        res_a = register_sample_user(client, email='usera@example.com').json()
        res_b = register_sample_user(client, email='userb@example.com').json()

        assert (
            client.get('/api/v1/users/me', headers={'Authorization': 'Bearer bad.jwt.token'}).status_code
            == 401
        )

        expired = create_access_token(res_a['user']['id'], expires_delta=timedelta(minutes=-5))
        assert (
            client.get('/api/v1/users/me', headers={'Authorization': f'Bearer {expired}'}).status_code
            == 401
        )

        me_b = client.get(
            '/api/v1/users/me',
            headers={'Authorization': f"Bearer {res_b['access_token']}"},
        ).json()
        assert me_b['email'] == 'userb@example.com'
        assert me_b['id'] != res_a['user']['id']

    def test_tc_be_13_alembic_initial_migration_creates_all_six_tables(self, tmp_path: Path):
        db_file = tmp_path / 'alembic_check.db'
        backend_dir = Path(__file__).resolve().parent.parent
        alembic_cfg = Config(str(backend_dir / 'alembic.ini'))
        alembic_cfg.set_main_option('script_location', str(backend_dir / 'alembic'))
        alembic_cfg.set_main_option('sqlalchemy.url', f'sqlite:///{db_file}')

        command.upgrade(alembic_cfg, 'head')

        engine = create_engine(f'sqlite:///{db_file}')
        tables = set(inspect(engine).get_table_names())
        engine.dispose()

        expected = {'users', 'categories', 'expenses', 'income', 'budgets', 'notifications'}
        assert expected.issubset(tables)

    def test_tc_be_14_production_rejects_default_jwt_secret(self):
        with pytest.raises(ValueError, match='JWT_SECRET_KEY'):
            Settings(_env_file=None, APP_ENV='production')

    def test_tc_be_14b_production_rejects_default_db_and_wildcard_cors(self):
        with pytest.raises(ValueError, match='DATABASE_URL'):
            Settings(
                _env_file=None,
                APP_ENV='production',
                JWT_SECRET_KEY='a-very-strong-production-secret-key-32-plus-chars',
            )
        with pytest.raises(ValueError, match='CORS_ORIGINS'):
            Settings(
                _env_file=None,
                APP_ENV='production',
                JWT_SECRET_KEY='a-very-strong-production-secret-key-32-plus-chars',
                DATABASE_URL='postgresql+psycopg://prod:realpass@db.example.com:5432/app',
                CORS_ORIGINS='*',
            )

    def test_tc_be_14c_refresh_token_rotation_and_logout_revocation(self, client):
        reg = register_sample_user(client, email='rot@example.com').json()
        refresh_res = client.post(
            '/api/v1/auth/refresh',
            json={'refresh_token': reg['refresh_token']},
        )
        assert refresh_res.status_code == 200
        new_tokens = refresh_res.json()
        assert new_tokens['access_token'] != reg['access_token']

        # Reusing rotated refresh token must fail
        assert (
            client.post('/api/v1/auth/refresh', json={'refresh_token': reg['refresh_token']}).status_code
            == 401
        )

        # Logout revokes current access token immediately
        headers = {'Authorization': f"Bearer {new_tokens['access_token']}"}
        assert (
            client.post(
                '/api/v1/auth/logout',
                headers=headers,
                json={'refresh_token': new_tokens['refresh_token']},
            ).status_code
            == 200
        )
        assert client.get('/api/v1/users/me', headers=headers).status_code == 401

    def test_tc_be_14d_health_endpoint_checks_database_and_rate_limiter_works(self, client):
        from app.core.limiter import limiter

        health = client.get('/health')
        assert health.status_code == 200
        assert health.json()['database'] == 'connected'

        limiter.enabled = True
        limiter.reset()
        for _idx in range(10):
            client.post('/api/v1/auth/login', json={'email': 'x@example.com', 'password': 'bad'})
        limited = client.post('/api/v1/auth/login', json={'email': 'x@example.com', 'password': 'bad'})
        assert limited.status_code == 429

    @pytest.mark.asyncio
    async def test_tc_be_14e_password_reset_single_use_expiry_and_anti_enumeration(
        self, client, db_session, monkeypatch
    ):
        from datetime import datetime

        from app.models.password_reset import PasswordResetToken

        register_sample_user(client, email='resetme@example.com', password='OldPassword@1')

        # Unknown email must return identical 200 without leaking existence
        unknown_res = client.post(
            '/api/v1/auth/forgot-password',
            json={'email': 'nobody@example.com'},
        )
        assert unknown_res.status_code == 200
        assert unknown_res.json()['dev_reset_token'] is None

        # Existing email receives dev token (hashed in DB, never plaintext)
        fp_res = client.post(
            '/api/v1/auth/forgot-password',
            json={'email': 'resetme@example.com'},
        )
        assert fp_res.status_code == 200
        assert fp_res.json()['message'] == unknown_res.json()['message']
        raw_token = fp_res.json()['dev_reset_token']
        assert raw_token

        db_row = await db_session.scalar(select(PasswordResetToken))
        assert db_row is not None
        assert db_row.token_hash != raw_token

        # Weak password rejected
        assert (
            client.post(
                '/api/v1/auth/reset-password',
                json={'token': raw_token, 'new_password': 'weak'},
            ).status_code
            == 422
        )

        # Valid reset succeeds, old password rejected, new password works, reuse blocked
        reset_res = client.post(
            '/api/v1/auth/reset-password',
            json={'token': raw_token, 'new_password': 'NewStrong@999'},
        )
        assert reset_res.status_code == 200
        assert (
            client.post(
                '/api/v1/auth/login',
                json={'email': 'resetme@example.com', 'password': 'OldPassword@1'},
            ).status_code
            == 401
        )
        assert (
            client.post(
                '/api/v1/auth/login',
                json={'email': 'resetme@example.com', 'password': 'NewStrong@999'},
            ).status_code
            == 200
        )
        assert (
            client.post(
                '/api/v1/auth/reset-password',
                json={'token': raw_token, 'new_password': 'AnotherStrong@1'},
            ).status_code
            == 400
        )

        # Expired token rejected
        fp2 = client.post(
            '/api/v1/auth/forgot-password',
            json={'email': 'resetme@example.com'},
        ).json()['dev_reset_token']
        latest_row = await db_session.scalar(
            select(PasswordResetToken).where(PasswordResetToken.used_at.is_(None))
        )
        latest_row.expires_at = datetime.now(UTC) - timedelta(minutes=1)
        await db_session.commit()
        assert (
            client.post(
                '/api/v1/auth/reset-password',
                json={'token': fp2, 'new_password': 'AnotherStrong@2'},
            ).status_code
            == 400
        )

    def test_tc_be_14f_httponly_cookie_refresh_csrf_and_request_size_limit(self, client):
        reg_res = register_sample_user(client, email='cookie@example.com')
        assert reg_res.status_code == 201
        set_cookie_hdr = reg_res.headers.get('set-cookie', '')
        assert 'et_refresh_token=' in set_cookie_hdr
        assert 'HttpOnly' in set_cookie_hdr
        assert reg_res.headers.get('x-content-type-options') == 'nosniff'
        assert reg_res.headers.get('x-frame-options') == 'DENY'
        assert reg_res.headers.get('cache-control') == 'no-store'

        # Refresh using HttpOnly cookie (untrusted Origin blocked)
        assert (
            client.post(
                '/api/v1/auth/refresh',
                headers={'Origin': 'https://evil.example.com'},
            ).status_code
            == 403
        )
        ok_refresh = client.post(
            '/api/v1/auth/refresh',
            headers={'Origin': 'http://localhost:5173'},
        )
        assert ok_refresh.status_code == 200
        assert ok_refresh.json()['access_token']

        # Oversized body (> 1 MB) rejected with 413
        oversized = {'full_name': 'Big', 'email': 'big@example.com', 'password': 'x' * 1_100_000}
        assert client.post('/api/v1/auth/register', json=oversized).status_code == 413

    def test_tc_be_14g_smtp_password_reset_delivery_and_html_escape(self, client, monkeypatch):
        import re
        import smtplib

        reg = client.post(
            '/api/v1/auth/register',
            json={
                'full_name': '<b>Sithavan</b>',
                'email': 'smtpuser@example.com',
                'password': 'OldPassword@1',
            },
        )
        assert reg.status_code == 201

        sent_messages = []

        class FakeSMTP:
            def __init__(self, host, port, timeout=10):
                self.host = host
                self.port = port
                self.started_tls = False
                self.logged_in = None

            def __enter__(self):
                return self

            def __exit__(self, *args):
                return False

            def starttls(self):
                self.started_tls = True

            def login(self, username, password):
                self.logged_in = (username, password)

            def send_message(self, msg):
                sent_messages.append((self.started_tls, self.logged_in, msg))

        monkeypatch.setattr(smtplib, 'SMTP', FakeSMTP)
        monkeypatch.setenv('APP_ENV', 'production')
        monkeypatch.setenv('JWT_SECRET_KEY', 'prod-super-strong-secret-key-at-least-32-chars')
        monkeypatch.setenv('DATABASE_URL', 'postgresql+psycopg://produser:StrongPw@db.internal:5432/prod_db')
        monkeypatch.setenv('CORS_ORIGINS', 'https://app.expensetracker.com')
        monkeypatch.setenv('FRONTEND_URL', 'https://app.expensetracker.com')
        monkeypatch.setenv('SMTP_HOST', 'smtp.example.com')
        monkeypatch.setenv('SMTP_PORT', '587')
        monkeypatch.setenv('SMTP_USERNAME', 'mailer')
        monkeypatch.setenv('SMTP_PASSWORD', 'mail-secret')
        monkeypatch.setenv('SMTP_FROM_EMAIL', 'no-reply@expensetracker.com')
        monkeypatch.setenv('REDIS_URL', 'redis://localhost:6379/0')

        from app.core.config import get_settings

        get_settings.cache_clear()
        try:
            res = client.post('/api/v1/auth/forgot-password', json={'email': 'smtpuser@example.com'})
            assert res.status_code == 200
            assert res.json()['dev_reset_token'] is None
            assert len(sent_messages) == 1
            started_tls, logged_in, msg = sent_messages[0]
            assert started_tls is True
            assert logged_in == ('mailer', 'mail-secret')
            assert msg['To'] == 'smtpuser@example.com'

            html_part = msg.get_body(preferencelist=('html',)).get_content()
            assert '&lt;b&gt;Sithavan&lt;/b&gt;' in html_part
            match = re.search(r'https://app\.expensetracker\.com/reset-password\?token=([^\s"<]+)', html_part)
            assert match is not None
            token = match.group(1)

            reset_res = client.post(
                '/api/v1/auth/reset-password',
                json={'token': token, 'new_password': 'NewStrongPassword@9'},
            )
            assert reset_res.status_code == 200
            assert reset_res.json()['password_reset'] is True
        finally:
            get_settings.cache_clear()

    def test_tc_be_14h_smtp_failure_still_returns_safe_200(self, client, monkeypatch):
        import smtplib

        register_sample_user(client, email='smtpfail@example.com')

        class FailingSMTP:
            def __init__(self, *_args, **_kwargs):
                raise smtplib.SMTPException('Simulated SMTP outage')

        monkeypatch.setattr(smtplib, 'SMTP', FailingSMTP)
        monkeypatch.setenv('SMTP_HOST', 'smtp.broken.local')

        from app.core.config import get_settings

        get_settings.cache_clear()
        try:
            res = client.post('/api/v1/auth/forgot-password', json={'email': 'smtpfail@example.com'})
            assert res.status_code == 200
            assert 'If an account with that email exists' in res.json()['message']
        finally:
            get_settings.cache_clear()

    def test_tc_be_14i_database_url_normalizes_railway_postgres_schemes(self):
        from app.core.config import Settings

        s1 = Settings(DATABASE_URL='postgres://u:p@postgres.railway.internal:5432/railway')
        s2 = Settings(DATABASE_URL='postgresql://u:p@postgres.railway.internal:5432/railway')
        assert s1.DATABASE_URL == 'postgresql+psycopg://u:p@postgres.railway.internal:5432/railway'
        assert s2.DATABASE_URL == 'postgresql+psycopg://u:p@postgres.railway.internal:5432/railway'
