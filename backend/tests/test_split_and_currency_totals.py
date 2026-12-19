"""Audit A1/A3 regressions: split shares must drive totals; currency is snapshotted."""

from datetime import date


def _register(client, email):
    res = client.post(
        '/api/v1/auth/register',
        json={'full_name': 'Split Tester', 'email': email, 'password': 'Password@123'},
    )
    assert res.status_code == 201
    return {'Authorization': f"Bearer {res.json()['access_token']}"}


def _category(client, headers, name):
    cats = client.get('/api/v1/categories?type=expense', headers=headers).json()
    return next(c for c in cats if c['name'] == name)


def test_split_shares_drive_dashboard_report_and_budget_totals(client):
    headers = _register(client, 'split-totals@example.com')
    client.patch('/api/v1/users/me', headers=headers, json={'currency': 'INR'})
    cat = _category(client, headers, 'Groceries')
    today = date.today().isoformat()

    created = client.post(
        '/api/v1/expenses',
        headers=headers,
        json={
            'category_id': cat['id'],
            'amount': 1000,
            'merchant': 'DMart',
            'description': 'Shared groceries',
            'expense_date': today,
            'splits': [{'person_name': 'Ravi', 'amount': 400}],
        },
    )
    assert created.status_code == 201
    body = created.json()
    assert body['currency'] == 'INR'
    assert body['your_share'] == 600.0

    dash = client.get('/api/v1/reports/dashboard', headers=headers).json()
    assert dash['total_expenses'] == 600.0
    assert dash['recent_transactions'][0]['amount'] == 600.0
    assert dash['recent_transactions'][0]['currency'] == 'INR'

    report = client.get(
        f'/api/v1/reports/transactions?start_date={today}&end_date={today}', headers=headers
    ).json()
    assert report['total_expenses'] == 600.0
    assert report['items'][0]['amount'] == 600.0
    assert report['items'][0]['currency'] == 'INR'

    month = today[:7]
    client.post(
        '/api/v1/budgets',
        headers=headers,
        json={'category_id': cat['id'], 'month': month, 'amount': 700},
    )
    budgets = client.get(f'/api/v1/budgets?month={month}', headers=headers).json()
    assert budgets[0]['spent'] == 600.0
    assert budgets[0]['is_exceeded'] is False


def test_transaction_currency_snapshot_survives_profile_change(client):
    headers = _register(client, 'currency-snap@example.com')
    client.patch('/api/v1/users/me', headers=headers, json={'currency': 'INR'})
    cat = _category(client, headers, 'Groceries')
    today = date.today().isoformat()

    client.post(
        '/api/v1/expenses',
        headers=headers,
        json={'category_id': cat['id'], 'amount': 250, 'expense_date': today},
    )
    client.patch('/api/v1/users/me', headers=headers, json={'currency': 'USD'})
    client.post(
        '/api/v1/expenses',
        headers=headers,
        json={'category_id': cat['id'], 'amount': 100, 'expense_date': today},
    )

    items = client.get('/api/v1/expenses', headers=headers).json()['items']
    by_amount = {item['amount']: item['currency'] for item in items}
    assert by_amount[250.0] == 'INR'
    assert by_amount[100.0] == 'USD'
