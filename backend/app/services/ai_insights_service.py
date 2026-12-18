import json
from datetime import date

import httpx
from pydantic import ValidationError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.cache import cache
from app.core.config import get_settings
from app.core.logging import logger
from app.models.user import User
from app.schemas.ai import AiInsightsResponse
from app.services.budget_service import BudgetService
from app.services.report_service import ReportService


class AiInsightsService:
    """
    Async read-only financial insights service.
    - Sends only anonymized, aggregated numerical snapshots (never PII).
    - Uses non-blocking httpx.AsyncClient.
    - Validates all AI responses with Pydantic and caches insights in Redis/memory.
    """

    def __init__(self, db: AsyncSession):
        self.db = db
        self.report_service = ReportService(db)
        self.budget_service = BudgetService(db)

    async def _build_anonymized_snapshot(self, user: User) -> dict:
        summary = await self.report_service.get_dashboard_summary(user)
        current_month = date.today().strftime('%Y-%m')
        budgets = await self.budget_service.list_budgets(user, month=current_month)

        savings_rate = (
            round(((summary.total_income - summary.total_expenses) / summary.total_income) * 100, 1)
            if summary.total_income > 0
            else 0.0
        )

        return {
            'currency': user.currency,
            'transaction_count': summary.transaction_count,
            'total_income': summary.total_income,
            'total_expenses': summary.total_expenses,
            'balance': summary.balance,
            'savings_rate_pct': savings_rate,
            'category_totals': [
                {'category': c.name, 'amount': c.value}
                for c in sorted(summary.category_breakdown, key=lambda x: x.value, reverse=True)
            ],
            'monthly_series': [
                {'month': m.month, 'income': m.income, 'expenses': m.expenses}
                for m in summary.monthly_series
            ],
            'current_month_budgets': [
                {
                    'scope': b.category.name if b.category else 'Overall Monthly',
                    'limit': float(b.amount),
                    'spent': b.spent,
                    'percentage': b.percentage,
                    'is_exceeded': b.is_exceeded,
                }
                for b in budgets
            ],
        }

    def _rule_based_insights(self, snapshot: dict, question: str | None = None) -> AiInsightsResponse:
        if snapshot['transaction_count'] == 0:
            return AiInsightsResponse(
                source='rule-based-fallback',
                summary=(
                    'No financial transactions recorded yet. Add income or expenses to unlock '
                    'personalized spending insights.'
                ),
                patterns=[],
                suggestions=[
                    'Create a monthly budget limit in the Budget page before logging expenses.'
                ],
                answer=(
                    'You have no recorded income or expenses yet, so there is no spending data to analyze.'
                    if question
                    else None
                ),
            )

        currency = snapshot['currency']
        income = snapshot['total_income']
        expenses = snapshot['total_expenses']
        balance = snapshot['balance']
        savings_rate = snapshot['savings_rate_pct']
        categories = snapshot['category_totals']
        budgets = snapshot['current_month_budgets']

        patterns: list[str] = []
        suggestions: list[str] = []

        if categories:
            top = categories[0]
            share = round((top['amount'] / expenses) * 100, 1) if expenses > 0 else 0.0
            patterns.append(
                f"Top spending category is {top['category']} at {top['amount']:.2f} {currency} ({share}% of expenses)."
            )

        exceeded = [b for b in budgets if b['is_exceeded']]
        if exceeded:
            names = ', '.join(b['scope'] for b in exceeded[:3])
            patterns.append(f'Current month budget exceeded for: {names}.')
            suggestions.append(
                f'Reduce discretionary spending in {exceeded[0]["scope"]} to recover your monthly target.'
            )

        if balance < 0:
            suggestions.append(
                f'Expenses exceed income by {abs(balance):.2f} {currency}; review top categories in Reports.'
            )
        elif savings_rate < 20.0 and income > 0:
            suggestions.append(
                f'Your savings rate is {savings_rate}%. Aim to set aside at least 20% ({income * 0.2:.2f} {currency}).'
            )
        else:
            suggestions.append(
                f'Healthy cash flow with a {savings_rate}% savings rate. Keep tracking monthly budgets consistently.'
            )

        if not budgets:
            suggestions.append('Set category-level budgets in the Budget page to receive early overspending alerts.')

        summary = (
            f'Across {snapshot["transaction_count"]} transactions, total income is {income:.2f} {currency}, '
            f'total expenses are {expenses:.2f} {currency}, and net balance is {balance:.2f} {currency} '
            f'(savings rate: {savings_rate}%).'
        )

        answer = None
        if question:
            q_lower = question.lower()
            if 'top' in q_lower or 'most' in q_lower or 'category' in q_lower or 'where' in q_lower:
                answer = (
                    patterns[0]
                    if patterns
                    else f'Total recorded expenses are {expenses:.2f} {currency}.'
                )
            elif 'budget' in q_lower:
                answer = (
                    f'{len(exceeded)} of {len(budgets)} budgets are currently exceeded this month.'
                    if budgets
                    else 'You have not configured any budgets for the current month yet.'
                )
            elif 'save' in q_lower or 'saving' in q_lower or 'balance' in q_lower:
                answer = f'Your current net balance is {balance:.2f} {currency} ({savings_rate}% savings rate).'
            else:
                answer = f'{summary} {suggestions[0]}'

        return AiInsightsResponse(
            source='rule-based-fallback',
            summary=summary,
            patterns=patterns,
            suggestions=suggestions,
            answer=answer,
        )

    async def _call_gemini_api(
        self, snapshot: dict, question: str | None = None
    ) -> AiInsightsResponse:
        settings = get_settings()
        url = f'{settings.AI_API_BASE_URL.rstrip("/")}/{settings.AI_MODEL}:generateContent'

        system_instruction = (
            'You are a read-only personal finance analyst. Analyze ONLY the anonymized JSON metrics provided. '
            'Return strict JSON with keys: "summary" (string), "patterns" (array of 1-4 concise strings), '
            '"suggestions" (array of 1-4 actionable budget strings), and "answer" (string or null). '
            'Never invent transactions or claim to modify records.'
        )
        user_payload = {
            'financial_snapshot': snapshot,
            'user_question': question,
        }

        body = {
            'systemInstruction': {'parts': [{'text': system_instruction}]},
            'contents': [{'role': 'user', 'parts': [{'text': json.dumps(user_payload)}]}],
            'generationConfig': {
                'responseMimeType': 'application/json',
                'temperature': 0.2,
            },
        }

        async with httpx.AsyncClient(timeout=settings.AI_TIMEOUT_SECONDS) as client:
            response = await client.post(
                url,
                headers={
                    'Content-Type': 'application/json',
                    'x-goog-api-key': settings.AI_API_KEY,
                },
                json=body,
            )
            response.raise_for_status()
            raw_json = response.json()

        text_output = raw_json['candidates'][0]['content']['parts'][0]['text']
        parsed = json.loads(text_output)
        return AiInsightsResponse(
            source='gemini-api',
            summary=parsed.get('summary', ''),
            patterns=parsed.get('patterns', []),
            suggestions=parsed.get('suggestions', []),
            answer=parsed.get('answer') if question else None,
        )

    async def get_insights(self, user: User, question: str | None = None) -> AiInsightsResponse:
        if not question:
            cached = await cache.get_json(f'ai:{user.id}:default')
            if cached is not None:
                return AiInsightsResponse.model_validate(cached)

        snapshot = await self._build_anonymized_snapshot(user)
        if snapshot['transaction_count'] == 0:
            return self._rule_based_insights(snapshot, question=question)

        settings = get_settings()
        if not settings.AI_API_KEY.strip():
            result = self._rule_based_insights(snapshot, question=question)
        else:
            try:
                result = await self._call_gemini_api(snapshot, question=question)
            except (
                httpx.HTTPError,
                KeyError,
                IndexError,
                TypeError,
                ValueError,
                ValidationError,
            ) as exc:
                logger.warning(
                    'AI insights API failed (%s); using validated fallback.',
                    type(exc).__name__,
                )
                result = self._rule_based_insights(snapshot, question=question)

        if not question:
            await cache.set_json(
                f'ai:{user.id}:default', result.model_dump(mode='json'), ttl_seconds=300
            )
        return result
