from datetime import date, timedelta


def register_user(client, email='budget@example.com'):
    res = client.post(
        '/api/v1/auth/register',
        json={'full_name': 'Budget User', 'email': email, 'password': 'Password@123'},
    )
    assert res.status_code == 201
    return {'Authorization': f"Bearer {res.json()['access_token']}"}


def get_cat(client, headers, cat_type):
    res = client.get(f'/api/v1/categories?type={cat_type}', headers=headers)
    return res.json()[0]


class TestBudgetsNotificationsReports:
    def test_tc_be_23_budget_upsert_usage_and_delete(self, client):
        headers = register_user(client)
        exp_cat = get_cat(client, headers, 'expense')
        today = date.today()
        month = today.strftime('%Y-%m')

        # Create category budget = 200
        b1 = client.post(
            '/api/v1/budgets',
            headers=headers,
            json={'category_id': exp_cat['id'], 'month': month, 'amount': 200.00},
        )
        assert b1.status_code == 200

        # Upsert same category+month to 300 (must update, not duplicate)
        b2 = client.post(
            '/api/v1/budgets',
            headers=headers,
            json={'category_id': exp_cat['id'], 'month': month, 'amount': 300.00},
        )
        assert b2.status_code == 200
        assert b2.json()['id'] == b1.json()['id']

        # Log 150 expense in that category
        client.post(
            '/api/v1/expenses',
            headers=headers,
            json={
                'category_id': exp_cat['id'],
                'amount': 150.00,
                'description': 'Half budget',
                'expense_date': today.isoformat(),
            },
        )

        budgets = client.get(f'/api/v1/budgets?month={month}', headers=headers).json()
        assert len(budgets) == 1
        assert budgets[0]['spent'] == 150.0
        assert budgets[0]['remaining'] == 150.0
        assert budgets[0]['percentage'] == 50.0
        assert budgets[0]['is_exceeded'] is False

        assert client.delete(f"/api/v1/budgets/{budgets[0]['id']}", headers=headers).status_code == 200
        assert client.get(f'/api/v1/budgets?month={month}', headers=headers).json() == []

    def test_tc_be_24_budget_exceeded_creates_notification_and_mark_read(self, client):
        headers = register_user(client, email='alerts@example.com')
        exp_cat = get_cat(client, headers, 'expense')
        today = date.today()
        month = today.strftime('%Y-%m')

        client.post(
            '/api/v1/budgets',
            headers=headers,
            json={'category_id': None, 'month': month, 'amount': 100.00},
        )
        client.post(
            '/api/v1/expenses',
            headers=headers,
            json={
                'category_id': exp_cat['id'],
                'amount': 125.00,
                'description': 'Overrun',
                'expense_date': today.isoformat(),
            },
        )

        budgets = client.get(f'/api/v1/budgets?month={month}', headers=headers).json()
        assert budgets[0]['is_exceeded'] is True
        assert budgets[0]['remaining'] == -25.0

        notifs = client.get('/api/v1/notifications', headers=headers).json()
        assert len(notifs) == 1
        assert notifs[0]['level'] == 'danger'
        assert notifs[0]['is_read'] is False

        read_res = client.patch(f"/api/v1/notifications/{notifs[0]['id']}/read", headers=headers)
        assert read_res.status_code == 200
        assert read_res.json()['is_read'] is True

    def test_tc_be_25_negative_budget_and_report_validation(self, client):
        headers = register_user(client, email='neg@example.com')
        inc_cat = get_cat(client, headers, 'income')
        month = date.today().strftime('%Y-%m')

        # Zero amount
        assert (
            client.post(
                '/api/v1/budgets',
                headers=headers,
                json={'month': month, 'amount': 0},
            ).status_code
            == 422
        )
        # Invalid month
        assert (
            client.post(
                '/api/v1/budgets',
                headers=headers,
                json={'month': '2026-13', 'amount': 100},
            ).status_code
            == 422
        )
        # Income category on expense budget
        assert (
            client.post(
                '/api/v1/budgets',
                headers=headers,
                json={'category_id': inc_cat['id'], 'month': month, 'amount': 100},
            ).status_code
            == 400
        )
        # Invalid date range in reports
        today = date.today()
        yesterday = today - timedelta(days=1)
        assert (
            client.get(
                f'/api/v1/reports/transactions?start_date={today.isoformat()}&end_date={yesterday.isoformat()}',
                headers=headers,
            ).status_code
            == 422
        )

    def test_tc_be_26_dashboard_and_reports_calculations_and_empty_state(self, client):
        headers = register_user(client, email='dash@example.com')

        # Empty state
        empty_dash = client.get('/api/v1/reports/dashboard', headers=headers).json()
        assert empty_dash['total_income'] == 0.0
        assert empty_dash['total_expenses'] == 0.0
        assert empty_dash['balance'] == 0.0
        assert empty_dash['transaction_count'] == 0

        exp_cat = get_cat(client, headers, 'expense')
        inc_cat = get_cat(client, headers, 'income')
        today = date.today()
        older = today - timedelta(days=40)

        client.post(
            '/api/v1/income',
            headers=headers,
            json={
                'category_id': inc_cat['id'],
                'amount': 2000.00,
                'source': 'Salary',
                'income_date': today.isoformat(),
            },
        )
        client.post(
            '/api/v1/expenses',
            headers=headers,
            json={
                'category_id': exp_cat['id'],
                'amount': 450.50,
                'description': 'Recent Expense',
                'expense_date': today.isoformat(),
            },
        )
        client.post(
            '/api/v1/expenses',
            headers=headers,
            json={
                'category_id': exp_cat['id'],
                'amount': 100.00,
                'description': 'Older Expense',
                'expense_date': older.isoformat(),
            },
        )

        dash = client.get('/api/v1/reports/dashboard', headers=headers).json()
        assert dash['total_income'] == 2000.0
        assert dash['total_expenses'] == 550.5
        assert dash['balance'] == 1449.5
        assert dash['transaction_count'] == 3

        # Filtered report for today only must exclude older expense
        rep = client.get(
            f'/api/v1/reports/transactions?start_date={today.isoformat()}&end_date={today.isoformat()}',
            headers=headers,
        ).json()
        assert rep['total_income'] == 2000.0
        assert rep['total_expenses'] == 450.5
        assert rep['net_savings'] == 1549.5
        assert len(rep['items']) == 2

    def test_tc_be_27_security_budget_and_report_user_isolation(self, client):
        headers_a = register_user(client, email='ua@example.com')
        headers_b = register_user(client, email='ub@example.com')
        exp_cat_a = get_cat(client, headers_a, 'expense')
        today = date.today()
        month = today.strftime('%Y-%m')

        # User A creates budget & expense that exceeds budget
        budget_a = client.post(
            '/api/v1/budgets',
            headers=headers_a,
            json={'category_id': None, 'month': month, 'amount': 50.00},
        ).json()
        client.post(
            '/api/v1/expenses',
            headers=headers_a,
            json={
                'category_id': exp_cat_a['id'],
                'amount': 100.00,
                'description': 'A Expense',
                'expense_date': today.isoformat(),
            },
        )
        notif_a = client.get('/api/v1/notifications', headers=headers_a).json()[0]

        # User B sets an overall budget of 50 -> spent must be 0.0 (never includes User A)
        client.post(
            '/api/v1/budgets',
            headers=headers_b,
            json={'category_id': None, 'month': month, 'amount': 50.00},
        )
        budgets_b = client.get(f'/api/v1/budgets?month={month}', headers=headers_b).json()
        assert budgets_b[0]['spent'] == 0.0
        assert budgets_b[0]['remaining'] == 50.0

        # User B cannot delete User A's budget or mark User A's notification read
        assert client.delete(f"/api/v1/budgets/{budget_a['id']}", headers=headers_b).status_code == 404
        assert (
            client.patch(f"/api/v1/notifications/{notif_a['id']}/read", headers=headers_b).status_code
            == 404
        )

        # Unauthenticated requests blocked
        assert client.get('/api/v1/budgets').status_code == 401
        assert client.get('/api/v1/reports/dashboard').status_code == 401
        assert client.get('/api/v1/notifications').status_code == 401
