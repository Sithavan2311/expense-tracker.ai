import asyncio
from datetime import date

import httpx
import pytest
from httpx import ASGITransport

from app.db.session import get_db
from app.main import app as fastapi_app


def _make_override_get_db(session_factory):
    async def override_get_db():
        async with session_factory() as db:
            try:
                yield db
            except Exception:
                await db.rollback()
                raise

    return override_get_db


@pytest.mark.asyncio
async def test_tc_con_01_concurrent_duplicate_registration_returns_409_never_500(session_factory):
    fastapi_app.dependency_overrides[get_db] = _make_override_get_db(session_factory)
    try:
        async with httpx.AsyncClient(
            transport=ASGITransport(app=fastapi_app), base_url='http://test'
        ) as ac:
            payload = {
                'full_name': 'Race User',
                'email': 'race@example.com',
                'password': 'Password@123',
            }
            responses = await asyncio.gather(
                ac.post('/api/v1/auth/register', json=payload),
                ac.post('/api/v1/auth/register', json=payload),
                ac.post('/api/v1/auth/register', json=payload),
            )
        codes = sorted(r.status_code for r in responses)
        assert codes.count(201) == 1
        assert all(c in (201, 409) for c in codes)
    finally:
        fastapi_app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_tc_con_02_concurrent_distinct_users_isolated(session_factory):
    fastapi_app.dependency_overrides[get_db] = _make_override_get_db(session_factory)
    try:
        async with httpx.AsyncClient(
            transport=ASGITransport(app=fastapi_app), base_url='http://test'
        ) as ac:
            reqs = [
                ac.post(
                    '/api/v1/auth/register',
                    json={
                        'full_name': f'User {i}',
                        'email': f'conuser{i}@example.com',
                        'password': 'Password@123',
                    },
                )
                for i in range(5)
            ]
            responses = await asyncio.gather(*reqs)
        assert all(r.status_code == 201 for r in responses)
        ids = {r.json()['user']['id'] for r in responses}
        assert len(ids) == 5
    finally:
        fastapi_app.dependency_overrides.clear()


def test_tc_con_03_04_05_sequential_and_parallel_transactions_budget_and_category_integrity(client):
    reg = client.post(
        '/api/v1/auth/register',
        json={'full_name': 'Edge User', 'email': 'edge@example.com', 'password': 'Password@123'},
    ).json()
    headers = {'Authorization': f"Bearer {reg['access_token']}"}
    exp_cat = client.get('/api/v1/categories?type=expense', headers=headers).json()[0]
    inc_cat = client.get('/api/v1/categories?type=income', headers=headers).json()[0]

    # TC-EDGE-02: Decimal precision trap (0.10 + 0.20 == 0.30, never 0.30000000000000004)
    today_str = date.today().isoformat()
    client.post(
        '/api/v1/expenses',
        headers=headers,
        json={'category_id': exp_cat['id'], 'amount': 0.10, 'description': 'A', 'expense_date': today_str},
    )
    client.post(
        '/api/v1/expenses',
        headers=headers,
        json={'category_id': exp_cat['id'], 'amount': 0.20, 'description': 'B', 'expense_date': today_str},
    )
    client.post(
        '/api/v1/income',
        headers=headers,
        json={'category_id': inc_cat['id'], 'amount': 1.00, 'source': 'Test', 'income_date': today_str},
    )
    dash = client.get('/api/v1/reports/dashboard', headers=headers).json()
    assert dash['total_expenses'] == 0.3
    assert dash['balance'] == 0.7

    # TC-EDGE-01: Month/year boundary isolation (2025-12-31 vs 2026-01-01)
    client.post(
        '/api/v1/expenses',
        headers=headers,
        json={'category_id': exp_cat['id'], 'amount': 100.00, 'description': 'NYE', 'expense_date': '2025-12-31'},
    )
    client.post(
        '/api/v1/expenses',
        headers=headers,
        json={'category_id': exp_cat['id'], 'amount': 250.00, 'description': 'Jan1', 'expense_date': '2026-01-01'},
    )
    client.post(
        '/api/v1/budgets',
        headers=headers,
        json={'category_id': None, 'month': '2026-01', 'amount': 500.00},
    )
    jan_budgets = client.get('/api/v1/budgets?month=2026-01', headers=headers).json()
    assert len(jan_budgets) == 1
    assert jan_budgets[0]['spent'] == 250.0
    assert jan_budgets[0]['remaining'] == 250.0

    dec_report = client.get(
        '/api/v1/reports/transactions?start_date=2025-12-01&end_date=2025-12-31',
        headers=headers,
    ).json()
    assert dec_report['total_expenses'] == 100.0
    assert len(dec_report['items']) == 1


@pytest.mark.asyncio
async def test_tc_con_04_concurrent_budget_upsert_no_500(session_factory):
    fastapi_app.dependency_overrides[get_db] = _make_override_get_db(session_factory)
    try:
        async with httpx.AsyncClient(
            transport=ASGITransport(app=fastapi_app), base_url='http://test'
        ) as ac:
            reg = (
                await ac.post(
                    '/api/v1/auth/register',
                    json={'full_name': 'Bdg Race', 'email': 'bdgrace@example.com', 'password': 'Password@123'},
                )
            ).json()
            headers = {'Authorization': f"Bearer {reg['access_token']}"}
            res_list = await asyncio.gather(
                ac.post('/api/v1/budgets', headers=headers, json={'month': '2026-02', 'amount': 400.00}),
                ac.post('/api/v1/budgets', headers=headers, json={'month': '2026-02', 'amount': 450.00}),
            )
            assert all(r.status_code == 200 for r in res_list)
            budgets = (await ac.get('/api/v1/budgets?month=2026-02', headers=headers)).json()
            assert len(budgets) == 1
    finally:
        fastapi_app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_tc_con_05_concurrent_duplicate_category_returns_409_never_500(session_factory):
    fastapi_app.dependency_overrides[get_db] = _make_override_get_db(session_factory)
    try:
        async with httpx.AsyncClient(
            transport=ASGITransport(app=fastapi_app), base_url='http://test'
        ) as ac:
            reg = (
                await ac.post(
                    '/api/v1/auth/register',
                    json={'full_name': 'Cat Race', 'email': 'catrace@example.com', 'password': 'Password@123'},
                )
            ).json()
            headers = {'Authorization': f"Bearer {reg['access_token']}"}
            payload = {'name': 'Crypto Fees', 'type': 'expense'}
            res_list = await asyncio.gather(
                ac.post('/api/v1/categories', headers=headers, json=payload),
                ac.post('/api/v1/categories', headers=headers, json=payload),
                ac.post('/api/v1/categories', headers=headers, json=payload),
            )
            codes = sorted(r.status_code for r in res_list)
            assert codes.count(201) == 1
            assert all(c in (201, 409) for c in codes)
    finally:
        fastapi_app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_tc_con_06_concurrent_expenses_against_budget_no_lost_total(session_factory):
    fastapi_app.dependency_overrides[get_db] = _make_override_get_db(session_factory)
    try:
        async with httpx.AsyncClient(
            transport=ASGITransport(app=fastapi_app), base_url='http://test'
        ) as ac:
            reg = (
                await ac.post(
                    '/api/v1/auth/register',
                    json={'full_name': 'Exp Race', 'email': 'exprace@example.com', 'password': 'Password@123'},
                )
            ).json()
            headers = {'Authorization': f"Bearer {reg['access_token']}"}
            exp_cat = (await ac.get('/api/v1/categories?type=expense', headers=headers)).json()[0]
            await ac.post(
                '/api/v1/budgets',
                headers=headers,
                json={'month': '2026-03', 'amount': 1000.00},
            )
            res_list = await asyncio.gather(
                *[
                    ac.post(
                        '/api/v1/expenses',
                        headers=headers,
                        json={
                            'category_id': exp_cat['id'],
                            'amount': 25.50,
                            'description': f'Concurrent {i}',
                            'expense_date': '2026-03-10',
                        },
                    )
                    for i in range(6)
                ]
            )
            assert all(r.status_code == 201 for r in res_list)
            budgets = (await ac.get('/api/v1/budgets?month=2026-03', headers=headers)).json()
            assert len(budgets) == 1
            assert budgets[0]['spent'] == 153.0
            assert budgets[0]['remaining'] == 847.0
    finally:
        fastapi_app.dependency_overrides.clear()


def test_tc_edge_03_health_returns_503_when_db_unavailable():
    from fastapi.testclient import TestClient

    async def broken_db():
        class BrokenSession:
            async def execute(self, *_args, **_kwargs):
                raise RuntimeError('DB connection dropped')

        yield BrokenSession()

    fastapi_app.dependency_overrides[get_db] = broken_db
    try:
        with TestClient(fastapi_app) as c:
            res = c.get('/health')
            assert res.status_code == 503
            assert res.json()['database'] == 'unreachable'
    finally:
        fastapi_app.dependency_overrides.clear()
