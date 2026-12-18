from datetime import date, timedelta

from app.repositories.user_repository import DEFAULT_STARTER_CATEGORIES


def create_user_headers(client, email='user1@example.com'):
    res = client.post(
        '/api/v1/auth/register',
        json={'full_name': 'Test User', 'email': email, 'password': 'Password@123'},
    )
    assert res.status_code == 201
    token = res.json()['access_token']
    return {'Authorization': f'Bearer {token}'}, res.json()['user']


def get_first_category(client, headers, cat_type):
    res = client.get(f'/api/v1/categories?type={cat_type}', headers=headers)
    assert res.status_code == 200
    return res.json()[0]


class TestCategoriesExpensesIncome:
    def test_tc_be_15_list_and_create_category(self, client):
        headers, _ = create_user_headers(client)
        list_res = client.get('/api/v1/categories', headers=headers)
        assert list_res.status_code == 200
        assert len(list_res.json()) == len(DEFAULT_STARTER_CATEGORIES)

        create_res = client.post(
            '/api/v1/categories',
            headers=headers,
            json={'name': 'Subscriptions', 'type': 'expense', 'color': '#8b5cf6', 'icon': 'Tv'},
        )
        assert create_res.status_code == 201
        assert create_res.json()['name'] == 'Subscriptions'

        exp_only = client.get('/api/v1/categories?type=expense', headers=headers).json()
        assert all(c['type'] == 'expense' for c in exp_only)

    def test_tc_be_16_duplicate_category_and_bad_color_rejected(self, client):
        headers, _ = create_user_headers(client)
        dup_res = client.post(
            '/api/v1/categories',
            headers=headers,
            json={'name': 'food & dining', 'type': 'expense', 'color': '#f43f5e'},
        )
        assert dup_res.status_code == 409

        bad_color = client.post(
            '/api/v1/categories',
            headers=headers,
            json={'name': 'Books', 'type': 'expense', 'color': 'red'},
        )
        assert bad_color.status_code == 422

    def test_tc_be_17_delete_category_blocked_when_in_use(self, client):
        headers, _ = create_user_headers(client)
        exp_cat = get_first_category(client, headers, 'expense')

        # Create unused category and delete it
        unused = client.post(
            '/api/v1/categories',
            headers=headers,
            json={'name': 'TempTag', 'type': 'expense', 'color': '#14b8a6'},
        ).json()
        assert client.delete(f"/api/v1/categories/{unused['id']}", headers=headers).status_code == 200

        # Attach an expense to exp_cat, then confirm deletion is blocked
        client.post(
            '/api/v1/expenses',
            headers=headers,
            json={
                'category_id': exp_cat['id'],
                'amount': 25.00,
                'description': 'Coffee',
                'expense_date': date.today().isoformat(),
            },
        )
        del_in_use = client.delete(f"/api/v1/categories/{exp_cat['id']}", headers=headers)
        assert del_in_use.status_code == 409

    def test_tc_be_18_expense_crud_and_numeric_json_serialization(self, client):
        headers, _ = create_user_headers(client)
        exp_cat = get_first_category(client, headers, 'expense')
        today = date.today().isoformat()

        create_res = client.post(
            '/api/v1/expenses',
            headers=headers,
            json={
                'category_id': exp_cat['id'],
                'amount': 42.75,
                'description': 'Groceries',
                'expense_date': today,
            },
        )
        assert create_res.status_code == 201
        created = create_res.json()
        assert isinstance(created['amount'], float)
        assert created['amount'] == 42.75
        assert created['category']['id'] == exp_cat['id']

        update_res = client.put(
            f"/api/v1/expenses/{created['id']}",
            headers=headers,
            json={
                'category_id': exp_cat['id'],
                'amount': 55.25,
                'description': 'Weekly Groceries',
                'expense_date': today,
            },
        )
        assert update_res.status_code == 200
        assert update_res.json()['amount'] == 55.25

        list_res = client.get('/api/v1/expenses?search=Weekly', headers=headers)
        assert list_res.status_code == 200
        assert list_res.json()['total'] == 1

        del_res = client.delete(f"/api/v1/expenses/{created['id']}", headers=headers)
        assert del_res.status_code == 200
        assert client.get('/api/v1/expenses', headers=headers).json()['total'] == 0

    def test_tc_be_19_income_crud_and_source_search(self, client):
        headers, _ = create_user_headers(client)
        inc_cat = get_first_category(client, headers, 'income')
        today = date.today().isoformat()

        create_res = client.post(
            '/api/v1/income',
            headers=headers,
            json={
                'category_id': inc_cat['id'],
                'amount': 3200.00,
                'source': 'Acme Corp Payroll',
                'description': 'December Salary',
                'income_date': today,
            },
        )
        assert create_res.status_code == 201
        created = create_res.json()

        search_res = client.get('/api/v1/income?search=Payroll', headers=headers)
        assert search_res.status_code == 200
        assert search_res.json()['total'] == 1

        update_res = client.put(
            f"/api/v1/income/{created['id']}",
            headers=headers,
            json={
                'category_id': inc_cat['id'],
                'amount': 3500.00,
                'source': 'Acme Corp Bonus',
                'description': 'Updated Salary',
                'income_date': today,
            },
        )
        assert update_res.status_code == 200
        assert update_res.json()['source'] == 'Acme Corp Bonus'

        assert client.delete(f"/api/v1/income/{created['id']}", headers=headers).status_code == 200

    def test_tc_be_20_negative_transaction_validations(self, client):
        headers, _ = create_user_headers(client)
        exp_cat = get_first_category(client, headers, 'expense')
        inc_cat = get_first_category(client, headers, 'income')
        today = date.today().isoformat()
        tomorrow = (date.today() + timedelta(days=1)).isoformat()

        # Negative & zero amount
        assert (
            client.post(
                '/api/v1/expenses',
                headers=headers,
                json={'category_id': exp_cat['id'], 'amount': -10, 'expense_date': today},
            ).status_code
            == 422
        )
        assert (
            client.post(
                '/api/v1/income',
                headers=headers,
                json={
                    'category_id': inc_cat['id'],
                    'amount': 0,
                    'source': 'Job',
                    'income_date': today,
                },
            ).status_code
            == 422
        )
        # Future date
        assert (
            client.post(
                '/api/v1/expenses',
                headers=headers,
                json={'category_id': exp_cat['id'], 'amount': 15, 'expense_date': tomorrow},
            ).status_code
            == 422
        )
        # Wrong category type (income category passed to expense endpoint)
        assert (
            client.post(
                '/api/v1/expenses',
                headers=headers,
                json={'category_id': inc_cat['id'], 'amount': 15, 'expense_date': today},
            ).status_code
            == 400
        )

    def test_tc_be_21_boundaries_pagination_and_empty_search(self, client):
        headers, _ = create_user_headers(client)
        exp_cat = get_first_category(client, headers, 'expense')
        today = date.today().isoformat()

        # Max amount boundary
        assert (
            client.post(
                '/api/v1/expenses',
                headers=headers,
                json={'category_id': exp_cat['id'], 'amount': 999999999.99, 'expense_date': today},
            ).status_code
            == 201
        )
        assert (
            client.post(
                '/api/v1/expenses',
                headers=headers,
                json={'category_id': exp_cat['id'], 'amount': 1000000000.00, 'expense_date': today},
            ).status_code
            == 422
        )
        # Description length boundary
        assert (
            client.post(
                '/api/v1/expenses',
                headers=headers,
                json={
                    'category_id': exp_cat['id'],
                    'amount': 1.00,
                    'description': 'x' * 255,
                    'expense_date': today,
                },
            ).status_code
            == 201
        )
        assert (
            client.post(
                '/api/v1/expenses',
                headers=headers,
                json={
                    'category_id': exp_cat['id'],
                    'amount': 1.00,
                    'description': 'x' * 256,
                    'expense_date': today,
                },
            ).status_code
            == 422
        )

        # Pagination check (2 valid expenses created above + 3 more = 5 total, page_size=2 -> 3 pages)
        for idx in range(3):
            client.post(
                '/api/v1/expenses',
                headers=headers,
                json={
                    'category_id': exp_cat['id'],
                    'amount': 10 + idx,
                    'description': f'Item {idx}',
                    'expense_date': today,
                },
            )
        p2 = client.get('/api/v1/expenses?page=2&page_size=2', headers=headers).json()
        assert p2['total'] == 5
        assert p2['total_pages'] == 3
        assert len(p2['items']) == 2

        empty_search = client.get('/api/v1/expenses?search=NONEXISTENT_XYZ', headers=headers).json()
        assert empty_search['total'] == 0
        assert empty_search['items'] == []

    def test_tc_be_22_security_user_isolation_and_sqli_protection(self, client):
        headers_a, _ = create_user_headers(client, email='alice@example.com')
        headers_b, _ = create_user_headers(client, email='bob@example.com')
        today = date.today().isoformat()

        cat_a = get_first_category(client, headers_a, 'expense')
        exp_a = client.post(
            '/api/v1/expenses',
            headers=headers_a,
            json={
                'category_id': cat_a['id'],
                'amount': 99.00,
                'description': 'Alice Private Expense',
                'expense_date': today,
            },
        ).json()

        # User B cannot see, update, or delete User A's records or attach User A's category
        assert client.get('/api/v1/expenses', headers=headers_b).json()['total'] == 0
        assert (
            client.put(
                f"/api/v1/expenses/{exp_a['id']}",
                headers=headers_b,
                json={'category_id': cat_a['id'], 'amount': 1.00, 'expense_date': today},
            ).status_code
            == 404
        )
        assert client.delete(f"/api/v1/expenses/{exp_a['id']}", headers=headers_b).status_code == 404
        assert client.delete(f"/api/v1/categories/{cat_a['id']}", headers=headers_b).status_code == 404
        assert (
            client.post(
                '/api/v1/expenses',
                headers=headers_b,
                json={'category_id': cat_a['id'], 'amount': 10.00, 'expense_date': today},
            ).status_code
            == 404
        )

        # SQL injection payload in search returns empty safely
        sqli = client.get("/api/v1/expenses?search=' OR '1'='1", headers=headers_b)
        assert sqli.status_code == 200
        assert sqli.json()['total'] == 0

        # Unauthenticated blocked
        assert client.get('/api/v1/expenses').status_code == 401
        assert client.get('/api/v1/income').status_code == 401
        assert client.get('/api/v1/categories').status_code == 401
