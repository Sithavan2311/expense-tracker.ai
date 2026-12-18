import {
  apiRequest,
  clearStoredTokens,
  getStoredToken,
  isFallbackAllowed,
  isLocalPreviewOnly,
  setStoredToken,
} from './api';
import { localAdapter } from './localStore';

async function withBackendFallback(apiFn, localFn) {
  if (isLocalPreviewOnly()) {
    return localFn();
  }
  try {
    return await apiFn();
  } catch (err) {
    if (err.isNetworkError && isFallbackAllowed()) {
      return localFn();
    }
    throw err;
  }
}

export const authService = {
  async register(payload) {
    const res = await withBackendFallback(
      () =>
        apiRequest('/auth/register', {
          method: 'POST',
          body: JSON.stringify(payload),
        }),
      () => localAdapter.register(payload)
    );
    if (res?.access_token) setStoredToken(res.access_token);
    return res;
  },

  async login(payload) {
    const res = await withBackendFallback(
      () =>
        apiRequest('/auth/login', {
          method: 'POST',
          body: JSON.stringify(payload),
        }),
      () => localAdapter.login(payload)
    );
    if (res?.access_token) setStoredToken(res.access_token);
    return res;
  },

  logout() {
    const token = getStoredToken();
    if (token && !token.startsWith('local_')) {
      apiRequest('/auth/logout', {
        method: 'POST',
      }).catch(() => {});
    }
    clearStoredTokens();
    localAdapter.logout();
  },

  forgotPassword(email) {
    return withBackendFallback(
      () =>
        apiRequest('/auth/forgot-password', {
          method: 'POST',
          body: JSON.stringify({ email }),
        }),
      () => localAdapter.forgotPassword(email)
    );
  },

  resetPassword(payload) {
    return withBackendFallback(
      () =>
        apiRequest('/auth/reset-password', {
          method: 'POST',
          body: JSON.stringify(payload),
        }),
      () => localAdapter.resetPassword(payload)
    );
  },

  getCurrentUser() {
    return withBackendFallback(
      () => apiRequest('/users/me'),
      () => localAdapter.getCurrentUser()
    );
  },

  updateProfile(payload) {
    return withBackendFallback(
      () =>
        apiRequest('/users/me', {
          method: 'PATCH',
          body: JSON.stringify(payload),
        }),
      () => localAdapter.updateProfile(payload)
    );
  },
};

export const categoryService = {
  list(type = '') {
    const qs = type ? `?type=${encodeURIComponent(type)}` : '';
    return withBackendFallback(
      () => apiRequest(`/categories${qs}`),
      () => localAdapter.listCategories(type)
    );
  },
  create(payload) {
    return withBackendFallback(
      () => apiRequest('/categories', { method: 'POST', body: JSON.stringify(payload) }),
      () => localAdapter.createCategory(payload)
    );
  },
  remove(id) {
    return withBackendFallback(
      () => apiRequest(`/categories/${id}`, { method: 'DELETE' }),
      () => localAdapter.deleteCategory(id)
    );
  },
};

export const expenseService = {
  list(params = {}) {
    const query = new URLSearchParams();
    if (params.search) query.set('search', params.search);
    if (params.category_id) query.set('category_id', params.category_id);
    if (params.page) query.set('page', String(params.page));
    if (params.page_size) query.set('page_size', String(params.page_size));
    const qs = query.toString() ? `?${query.toString()}` : '';

    return withBackendFallback(
      () => apiRequest(`/expenses${qs}`),
      () => localAdapter.listExpenses(params)
    );
  },
  create(payload) {
    return withBackendFallback(
      () => apiRequest('/expenses', { method: 'POST', body: JSON.stringify(payload) }),
      () => localAdapter.createExpense(payload)
    );
  },
  update(id, payload) {
    return withBackendFallback(
      () => apiRequest(`/expenses/${id}`, { method: 'PUT', body: JSON.stringify(payload) }),
      () => localAdapter.updateExpense(id, payload)
    );
  },
  remove(id) {
    return withBackendFallback(
      () => apiRequest(`/expenses/${id}`, { method: 'DELETE' }),
      () => localAdapter.deleteExpense(id)
    );
  },
};

export const incomeService = {
  list(params = {}) {
    const query = new URLSearchParams();
    if (params.search) query.set('search', params.search);
    if (params.category_id) query.set('category_id', params.category_id);
    if (params.page) query.set('page', String(params.page));
    if (params.page_size) query.set('page_size', String(params.page_size));
    const qs = query.toString() ? `?${query.toString()}` : '';

    return withBackendFallback(
      () => apiRequest(`/income${qs}`),
      () => localAdapter.listIncome(params)
    );
  },
  create(payload) {
    return withBackendFallback(
      () => apiRequest('/income', { method: 'POST', body: JSON.stringify(payload) }),
      () => localAdapter.createIncome(payload)
    );
  },
  update(id, payload) {
    return withBackendFallback(
      () => apiRequest(`/income/${id}`, { method: 'PUT', body: JSON.stringify(payload) }),
      () => localAdapter.updateIncome(id, payload)
    );
  },
  remove(id) {
    return withBackendFallback(
      () => apiRequest(`/income/${id}`, { method: 'DELETE' }),
      () => localAdapter.deleteIncome(id)
    );
  },
};

export const budgetService = {
  list(month) {
    const qs = month ? `?month=${encodeURIComponent(month)}` : '';
    return withBackendFallback(
      () => apiRequest(`/budgets${qs}`),
      () => localAdapter.listBudgets(month)
    );
  },
  save(payload) {
    return withBackendFallback(
      () => apiRequest('/budgets', { method: 'POST', body: JSON.stringify(payload) }),
      () => localAdapter.upsertBudget(payload)
    );
  },
  remove(id) {
    return withBackendFallback(
      () => apiRequest(`/budgets/${id}`, { method: 'DELETE' }),
      () => localAdapter.deleteBudget(id)
    );
  },
};

export const dashboardService = {
  getSummary() {
    return withBackendFallback(
      () => apiRequest('/reports/dashboard'),
      () => localAdapter.getDashboardSummary()
    );
  },
  getReports(params = {}) {
    const query = new URLSearchParams();
    if (params.start_date) query.set('start_date', params.start_date);
    if (params.end_date) query.set('end_date', params.end_date);
    if (params.category_id) query.set('category_id', params.category_id);
    if (params.page) query.set('page', String(params.page));
    if (params.page_size) query.set('page_size', String(params.page_size));
    const qs = query.toString() ? `?${query.toString()}` : '';
    return withBackendFallback(
      () => apiRequest(`/reports/transactions${qs}`),
      () => localAdapter.getReports(params)
    );
  },
  listNotifications() {
    return withBackendFallback(
      () => apiRequest('/notifications'),
      () => localAdapter.listNotifications()
    );
  },
  markNotificationRead(id) {
    return withBackendFallback(
      () => apiRequest(`/notifications/${id}/read`, { method: 'PATCH' }),
      () => localAdapter.markNotificationRead(id)
    );
  },
  getAiInsights() {
    return withBackendFallback(
      () => apiRequest('/ai/insights'),
      () => localAdapter.getAiInsights()
    );
  },
  askAiQuestion(question) {
    return withBackendFallback(
      () => apiRequest('/ai/ask', { method: 'POST', body: JSON.stringify({ question }) }),
      () => localAdapter.getAiInsights(question)
    );
  },
};
