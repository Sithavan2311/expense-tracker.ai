import json
from datetime import date

import httpx
import pytest
from sqlalchemy import func, select

from app.core.config import get_settings
from app.models.budget import Budget
from app.models.category import Category
from app.models.expense import Expense
from app.models.income import Income


def setup_user_with_transactions(client, email='aiuser@example.com'):
    reg = client.post(
        '/api/v1/auth/register',
        json={'full_name': 'Private Name PII', 'email': email, 'password': 'Password@123'},
    ).json()
    headers = {'Authorization': f"Bearer {reg['access_token']}"}
    user_id = reg['user']['id']

    exp_cats = client.get('/api/v1/categories?type=expense', headers=headers).json()
    exp_cat = next((c for c in exp_cats if c['name'] == 'Food & Dining'), exp_cats[0])
    inc_cat = client.get('/api/v1/categories?type=income', headers=headers).json()[0]
    today = date.today().isoformat()

    client.post(
        '/api/v1/income',
        headers=headers,
        json={
            'category_id': inc_cat['id'],
            'amount': 4000.00,
            'source': 'Private Employer Inc',
            'income_date': today,
        },
    )
    client.post(
        '/api/v1/expenses',
        headers=headers,
        json={
            'category_id': exp_cat['id'],
            'amount': 650.00,
            'description': 'Secret Medical Visit PII',
            'expense_date': today,
        },
    )
    return headers, user_id


class TestAiInsightsEvaluation:
    def test_tc_ai_01_empty_transactions_returns_safe_summary_without_api_call(
        self, client, monkeypatch
    ):
        reg = client.post(
            '/api/v1/auth/register',
            json={'full_name': 'Empty User', 'email': 'emptyai@example.com', 'password': 'Password@123'},
        ).json()
        headers = {'Authorization': f"Bearer {reg['access_token']}"}

        called = False

        async def fail_if_called(*_args, **_kwargs):
            nonlocal called
            called = True
            raise AssertionError('External AI API should not be called for 0 transactions.')

        monkeypatch.setattr(httpx.AsyncClient, 'post', fail_if_called)

        res = client.get('/api/v1/ai/insights', headers=headers)
        assert res.status_code == 200
        body = res.json()
        assert body['source'] == 'rule-based-fallback'
        assert 'No financial transactions' in body['summary']
        assert called is False

    def test_tc_ai_02_valid_ai_response_validated_and_pii_protected(self, client, monkeypatch):
        headers, user_id = setup_user_with_transactions(client)
        settings = get_settings()
        monkeypatch.setattr(settings, 'AI_API_KEY', 'test-secret-ai-key')

        captured_payload = {}

        class FakeResponse:
            def raise_for_status(self):
                return None

            def json(self):
                return {
                    'candidates': [
                        {
                            'content': {
                                'parts': [
                                    {
                                        'text': json.dumps(
                                            {
                                                'summary': 'Strong positive cash flow with 83.8% savings.',
                                                'patterns': ['Food & Dining accounts for 100% of expenses.'],
                                                'suggestions': ['Keep setting aside 20% monthly into savings.'],
                                                'answer': None,
                                            }
                                        )
                                    }
                                ]
                            }
                        }
                    ]
                }

        async def mock_post(self, url, headers=None, json=None):
            captured_payload['body'] = json
            return FakeResponse()

        monkeypatch.setattr(httpx.AsyncClient, 'post', mock_post)

        res = client.get('/api/v1/ai/insights', headers=headers)
        assert res.status_code == 200
        data = res.json()
        assert data['source'] == 'gemini-api'
        assert 'Strong positive cash flow' in data['summary']

        # Verify zero PII leaked in outgoing request body
        serialized = json.dumps(captured_payload['body'])
        assert 'aiuser@example.com' not in serialized
        assert 'Private Name PII' not in serialized
        assert user_id not in serialized
        assert 'Secret Medical Visit PII' not in serialized
        assert 'Private Employer Inc' not in serialized

    def test_tc_ai_03_malformed_ai_output_triggers_validation_fallback(self, client, monkeypatch):
        headers, _ = setup_user_with_transactions(client, email='malformed@example.com')
        settings = get_settings()
        monkeypatch.setattr(settings, 'AI_API_KEY', 'test-secret-ai-key')

        class BadSchemaResponse:
            def raise_for_status(self):
                return None

            def json(self):
                return {
                    'candidates': [
                        {'content': {'parts': [{'text': '{"summary": "ok"}'}]}}  # summary < 5 chars fails schema
                    ]
                }

        async def bad_post(*args, **kwargs):
            return BadSchemaResponse()

        monkeypatch.setattr(httpx.AsyncClient, 'post', bad_post)

        res = client.get('/api/v1/ai/insights', headers=headers)
        assert res.status_code == 200
        assert res.json()['source'] == 'rule-based-fallback'

    def test_tc_ai_04_ai_api_failure_handled_gracefully_without_leaking_key(self, client, monkeypatch):
        headers, _ = setup_user_with_transactions(client, email='failai@example.com')
        settings = get_settings()
        monkeypatch.setattr(settings, 'AI_API_KEY', 'SUPER-SECRET-DO-NOT-LEAK')

        async def raise_timeout(*_args, **_kwargs):
            raise httpx.ReadTimeout('Connection timed out')

        monkeypatch.setattr(httpx.AsyncClient, 'post', raise_timeout)

        res = client.get('/api/v1/ai/insights', headers=headers)
        assert res.status_code == 200
        assert res.json()['source'] == 'rule-based-fallback'
        assert 'SUPER-SECRET-DO-NOT-LEAK' not in res.text

    def test_tc_ai_05_natural_language_ask_validation_and_auth(self, client, monkeypatch):
        headers, _ = setup_user_with_transactions(client, email='askai@example.com')
        settings = get_settings()
        monkeypatch.setattr(settings, 'AI_API_KEY', '')

        # Unauthenticated blocked
        assert client.post('/api/v1/ai/ask', json={'question': 'Where did I spend most?'}).status_code == 401
        # Too short question rejected
        assert client.post('/api/v1/ai/ask', headers=headers, json={'question': 'hi'}).status_code == 422

        res = client.post(
            '/api/v1/ai/ask',
            headers=headers,
            json={'question': 'What is my top spending category?'},
        )
        assert res.status_code == 200
        assert res.json()['answer']
        assert 'Food & Dining' in res.json()['answer']

    @pytest.mark.asyncio
    async def test_tc_ai_06_read_only_invariant_never_mutates_financial_records(self, client, db_session, monkeypatch):
        headers, user_id = setup_user_with_transactions(client, email='readonly@example.com')
        settings = get_settings()
        monkeypatch.setattr(settings, 'AI_API_KEY', '')

        before = (
            await db_session.scalar(select(func.count(Expense.id)).where(Expense.user_id == user_id)),
            await db_session.scalar(select(func.count(Income.id)).where(Income.user_id == user_id)),
            await db_session.scalar(select(func.count(Budget.id)).where(Budget.user_id == user_id)),
            await db_session.scalar(select(func.count(Category.id)).where(Category.user_id == user_id)),
        )

        client.get('/api/v1/ai/insights', headers=headers)
        client.post('/api/v1/ai/ask', headers=headers, json={'question': 'Check my balance'})

        after = (
            await db_session.scalar(select(func.count(Expense.id)).where(Expense.user_id == user_id)),
            await db_session.scalar(select(func.count(Income.id)).where(Income.user_id == user_id)),
            await db_session.scalar(select(func.count(Budget.id)).where(Budget.user_id == user_id)),
            await db_session.scalar(select(func.count(Category.id)).where(Category.user_id == user_id)),
        )
        assert before == after
