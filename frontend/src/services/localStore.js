import { getCurrentMonth } from '../utils/formatters';

const DB_KEY = 'expense_tracker_local_db_v1';
const SESSION_KEY = 'expense_tracker_session_v1';

function readDb() {
  try {
    const raw = localStorage.getItem(DB_KEY);
    if (raw) return JSON.parse(raw);
  } catch {
    // Ignore storage parse failure and start clean
  }
  return {
    users: [],
    categories: [],
    expenses: [],
    income: [],
    budgets: [],
    notifications: [],
  };
}

function writeDb(db) {
  localStorage.setItem(DB_KEY, JSON.stringify(db));
}

function createId(prefix) {
  return `${prefix}_${Date.now()}_${Math.random().toString(36).slice(2, 8)}`;
}

function defaultCategoriesForUser(userId) {
  const now = new Date().toISOString();
  const defaults = [
    { name: 'Food & Dining', type: 'expense', color: '#f43f5e', icon: 'Utensils' },
    { name: 'Transport', type: 'expense', color: '#f59e0b', icon: 'Car' },
    { name: 'Housing & Bills', type: 'expense', color: '#8b5cf6', icon: 'Home' },
    { name: 'Shopping', type: 'expense', color: '#ec4899', icon: 'ShoppingBag' },
    { name: 'Salary', type: 'income', color: '#10b981', icon: 'Briefcase' },
    { name: 'Freelance', type: 'income', color: '#0ea5e9', icon: 'Laptop' },
  ];
  return defaults.map((item) => ({
    id: createId('cat'),
    user_id: userId,
    ...item,
    created_at: now,
    updated_at: now,
  }));
}

function requireSessionUser(db) {
  const raw = localStorage.getItem(SESSION_KEY);
  if (!raw) throw new Error('Authentication required. Please log in.');
  const session = JSON.parse(raw);
  const user = db.users.find((u) => u.id === session.userId);
  if (!user) throw new Error('Session expired. Please log in again.');
  return user;
}

function addNotificationIfUnique(db, userId, title, message, level) {
  const duplicate = db.notifications.some(
    (n) =>
      n.user_id === userId &&
      !n.is_read &&
      n.title === title &&
      n.message === message
  );
  if (duplicate) return;
  db.notifications.unshift({
    id: createId('notif'),
    user_id: userId,
    title,
    message,
    level,
    is_read: false,
    created_at: new Date().toISOString(),
  });
}

function evaluateBudgetAlerts(db, user, month) {
  const userBudgets = db.budgets.filter((b) => b.user_id === user.id && b.month === month);
  const monthExpenses = db.expenses.filter(
    (e) => e.user_id === user.id && e.expense_date.startsWith(month)
  );
  const alertPct = user.monthly_budget_alert_pct ?? 80;

  for (const budget of userBudgets) {
    const spent = budget.category_id
      ? monthExpenses
          .filter((e) => e.category_id === budget.category_id)
          .reduce((sum, e) => sum + Number(e.amount), 0)
      : monthExpenses.reduce((sum, e) => sum + Number(e.amount), 0);

    const pct = budget.amount > 0 ? (spent / budget.amount) * 100 : 0;
    const catName = budget.category_id
      ? db.categories.find((c) => c.id === budget.category_id)?.name || 'Category'
      : 'Overall Monthly Budget';

    if (pct >= 100) {
      addNotificationIfUnique(
        db,
        user.id,
        `Budget Exceeded: ${catName}`,
        `You spent ${spent.toFixed(2)} of ${Number(budget.amount).toFixed(2)} for ${month}.`,
        'danger'
      );
    } else if (pct >= alertPct) {
      addNotificationIfUnique(
        db,
        user.id,
        `Budget Warning: ${catName}`,
        `You reached ${pct.toFixed(0)}% of your ${month} budget.`,
        'warning'
      );
    }
  }
}

export const localAdapter = {
  register({ full_name, email, password }) {
    const db = readDb();
    const normalizedEmail = email.trim().toLowerCase();
    if (db.users.some((u) => u.email === normalizedEmail)) {
      throw new Error('An account with this email already exists.');
    }
    const now = new Date().toISOString();
    const user = {
      id: createId('usr'),
      full_name: full_name.trim(),
      email: normalizedEmail,
      password_hash: btoa(password), // Local preview only; real bcrypt runs in FastAPI backend
      currency: 'USD',
      monthly_budget_alert_pct: 80,
      created_at: now,
      updated_at: now,
    };
    db.users.push(user);
    db.categories.push(...defaultCategoriesForUser(user.id));
    writeDb(db);

    const token = `local_${user.id}_${Date.now()}`;
    localStorage.setItem(SESSION_KEY, JSON.stringify({ token, userId: user.id }));
    return { access_token: token, user: sanitizeUser(user) };
  },

  login({ email, password }) {
    const db = readDb();
    const normalizedEmail = email.trim().toLowerCase();
    const user = db.users.find((u) => u.email === normalizedEmail);
    if (!user || user.password_hash !== btoa(password)) {
      throw new Error('Invalid email or password.');
    }
    const token = `local_${user.id}_${Date.now()}`;
    localStorage.setItem(SESSION_KEY, JSON.stringify({ token, userId: user.id }));
    return { access_token: token, user: sanitizeUser(user) };
  },

  logout() {
    localStorage.removeItem(SESSION_KEY);
  },

  forgotPassword(email) {
    const db = readDb();
    const normalized = String(email || '').trim().toLowerCase();
    const user = db.users.find((u) => u.email === normalized);
    let devToken = null;
    if (user) {
      devToken = `local_reset_${user.id}_${Date.now()}`;
      db.resetTokens = db.resetTokens || {};
      db.resetTokens[devToken] = { userId: user.id, used: false };
      writeDb(db);
    }
    return {
      message: 'If an account with that email exists, a password reset link has been issued.',
      dev_reset_token: devToken,
    };
  },

  resetPassword({ token, new_password }) {
    const db = readDb();
    const entry = db.resetTokens?.[token];
    if (!entry || entry.used) {
      throw new Error('Invalid or already used password reset token.');
    }
    const user = db.users.find((u) => u.id === entry.userId);
    if (!user) throw new Error('Account not found.');
    user.password_hash = btoa(new_password);
    user.updated_at = new Date().toISOString();
    entry.used = true;
    writeDb(db);
    return { password_reset: true };
  },

  getCurrentUser() {
    const db = readDb();
    const user = requireSessionUser(db);
    return sanitizeUser(user);
  },

  updateProfile(payload) {
    const db = readDb();
    const user = requireSessionUser(db);
    if (payload.full_name !== undefined) user.full_name = payload.full_name.trim();
    if (payload.currency !== undefined) user.currency = payload.currency;
    if (payload.monthly_budget_alert_pct !== undefined) {
      user.monthly_budget_alert_pct = Number(payload.monthly_budget_alert_pct);
    }
    user.updated_at = new Date().toISOString();
    writeDb(db);
    return sanitizeUser(user);
  },

  listCategories(type = '') {
    const db = readDb();
    const user = requireSessionUser(db);
    return db.categories.filter(
      (c) => c.user_id === user.id && (!type || c.type === type)
    );
  },

  createCategory(payload) {
    const db = readDb();
    const user = requireSessionUser(db);
    const name = payload.name.trim();
    const exists = db.categories.some(
      (c) =>
        c.user_id === user.id &&
        c.type === payload.type &&
        c.name.toLowerCase() === name.toLowerCase()
    );
    if (exists) throw new Error(`Category "${name}" already exists for ${payload.type}.`);
    const now = new Date().toISOString();
    const category = {
      id: createId('cat'),
      user_id: user.id,
      name,
      type: payload.type,
      color: payload.color || '#6366f1',
      icon: payload.icon || 'Tag',
      created_at: now,
      updated_at: now,
    };
    db.categories.push(category);
    writeDb(db);
    return category;
  },

  deleteCategory(id) {
    const db = readDb();
    const user = requireSessionUser(db);
    const inUse =
      db.expenses.some((e) => e.user_id === user.id && e.category_id === id) ||
      db.income.some((i) => i.user_id === user.id && i.category_id === id);
    if (inUse) {
      throw new Error('Cannot delete a category that has existing transactions.');
    }
    db.categories = db.categories.filter((c) => !(c.id === id && c.user_id === user.id));
    writeDb(db);
    return { deleted: true };
  },

  listExpenses({ search = '', category_id = '', page = 1, page_size = 8 } = {}) {
    const db = readDb();
    const user = requireSessionUser(db);
    const cats = new Map(db.categories.filter((c) => c.user_id === user.id).map((c) => [c.id, c]));
    let items = db.expenses
      .filter((e) => e.user_id === user.id)
      .map((e) => ({ ...e, category: cats.get(e.category_id) || null }));

    if (category_id) items = items.filter((e) => e.category_id === category_id);
    if (search.trim()) {
      const q = search.trim().toLowerCase();
      items = items.filter(
        (e) =>
          (e.description || '').toLowerCase().includes(q) ||
          (e.category?.name || '').toLowerCase().includes(q)
      );
    }
    items.sort((a, b) => b.expense_date.localeCompare(a.expense_date));
    return paginate(items, page, page_size);
  },

  createExpense(payload) {
    const db = readDb();
    const user = requireSessionUser(db);
    const cat = db.categories.find(
      (c) => c.id === payload.category_id && c.user_id === user.id && c.type === 'expense'
    );
    if (!cat) throw new Error('Valid expense category is required.');
    const now = new Date().toISOString();
    const splits = (payload.splits || []).map((s, i) => ({
      id: createId('split'),
      person_name: s.person_name,
      amount: Number(Number(s.amount).toFixed(2)),
      _idx: i,
    }));
    const item = {
      id: createId('exp'),
      user_id: user.id,
      category_id: cat.id,
      amount: Number(Number(payload.amount).toFixed(2)),
      merchant: (payload.merchant || '').trim(),
      description: (payload.description || '').trim(),
      expense_date: payload.expense_date,
      splits: splits.map(({ _idx, ...rest }) => rest),
      your_share: Number(
        (Number(payload.amount) - splits.reduce((sum, s) => sum + s.amount, 0)).toFixed(2)
      ),
      created_at: now,
      updated_at: now,
    };
    db.expenses.push(item);
    evaluateBudgetAlerts(db, user, item.expense_date.slice(0, 7));
    writeDb(db);
    return { ...item, category: cat };
  },

  updateExpense(id, payload) {
    const db = readDb();
    const user = requireSessionUser(db);
    const idx = db.expenses.findIndex((e) => e.id === id && e.user_id === user.id);
    if (idx === -1) throw new Error('Expense record not found.');
    const cat = db.categories.find(
      (c) => c.id === payload.category_id && c.user_id === user.id && c.type === 'expense'
    );
    if (!cat) throw new Error('Valid expense category is required.');
    const splits = (payload.splits || []).map((s) => ({
      id: createId('split'),
      person_name: s.person_name,
      amount: Number(Number(s.amount).toFixed(2)),
    }));
    db.expenses[idx] = {
      ...db.expenses[idx],
      category_id: cat.id,
      amount: Number(Number(payload.amount).toFixed(2)),
      merchant: (payload.merchant || '').trim(),
      description: (payload.description || '').trim(),
      expense_date: payload.expense_date,
      splits,
      your_share: Number(
        (Number(payload.amount) - splits.reduce((sum, s) => sum + s.amount, 0)).toFixed(2)
      ),
      updated_at: new Date().toISOString(),
    };
    evaluateBudgetAlerts(db, user, payload.expense_date.slice(0, 7));
    writeDb(db);
    return { ...db.expenses[idx], category: cat };
  },

  deleteExpense(id) {
    const db = readDb();
    const user = requireSessionUser(db);
    const prev = db.expenses.length;
    db.expenses = db.expenses.filter((e) => !(e.id === id && e.user_id === user.id));
    if (db.expenses.length === prev) throw new Error('Expense record not found.');
    writeDb(db);
    return { deleted: true };
  },

  listIncome({ search = '', category_id = '', page = 1, page_size = 8 } = {}) {
    const db = readDb();
    const user = requireSessionUser(db);
    const cats = new Map(db.categories.filter((c) => c.user_id === user.id).map((c) => [c.id, c]));
    let items = db.income
      .filter((i) => i.user_id === user.id)
      .map((i) => ({ ...i, category: cats.get(i.category_id) || null }));

    if (category_id) items = items.filter((i) => i.category_id === category_id);
    if (search.trim()) {
      const q = search.trim().toLowerCase();
      items = items.filter(
        (i) =>
          (i.source || '').toLowerCase().includes(q) ||
          (i.description || '').toLowerCase().includes(q) ||
          (i.category?.name || '').toLowerCase().includes(q)
      );
    }
    items.sort((a, b) => b.income_date.localeCompare(a.income_date));
    return paginate(items, page, page_size);
  },

  createIncome(payload) {
    const db = readDb();
    const user = requireSessionUser(db);
    const cat = db.categories.find(
      (c) => c.id === payload.category_id && c.user_id === user.id && c.type === 'income'
    );
    if (!cat) throw new Error('Valid income category is required.');
    const now = new Date().toISOString();
    const item = {
      id: createId('inc'),
      user_id: user.id,
      category_id: cat.id,
      amount: Number(Number(payload.amount).toFixed(2)),
      source: (payload.source || '').trim(),
      description: (payload.description || '').trim(),
      income_date: payload.income_date,
      created_at: now,
      updated_at: now,
    };
    db.income.push(item);
    writeDb(db);
    return { ...item, category: cat };
  },

  updateIncome(id, payload) {
    const db = readDb();
    const user = requireSessionUser(db);
    const idx = db.income.findIndex((i) => i.id === id && i.user_id === user.id);
    if (idx === -1) throw new Error('Income record not found.');
    const cat = db.categories.find(
      (c) => c.id === payload.category_id && c.user_id === user.id && c.type === 'income'
    );
    if (!cat) throw new Error('Valid income category is required.');
    db.income[idx] = {
      ...db.income[idx],
      category_id: cat.id,
      amount: Number(Number(payload.amount).toFixed(2)),
      source: (payload.source || '').trim(),
      description: (payload.description || '').trim(),
      income_date: payload.income_date,
      updated_at: new Date().toISOString(),
    };
    writeDb(db);
    return { ...db.income[idx], category: cat };
  },

  deleteIncome(id) {
    const db = readDb();
    const user = requireSessionUser(db);
    const prev = db.income.length;
    db.income = db.income.filter((i) => !(i.id === id && i.user_id === user.id));
    if (db.income.length === prev) throw new Error('Income record not found.');
    writeDb(db);
    return { deleted: true };
  },

  listBudgets(month = getCurrentMonth()) {
    const db = readDb();
    const user = requireSessionUser(db);
    const cats = new Map(db.categories.filter((c) => c.user_id === user.id).map((c) => [c.id, c]));
    const monthExpenses = db.expenses.filter(
      (e) => e.user_id === user.id && e.expense_date.startsWith(month)
    );

    return db.budgets
      .filter((b) => b.user_id === user.id && b.month === month)
      .map((b) => {
        const spent = b.category_id
          ? monthExpenses
              .filter((e) => e.category_id === b.category_id)
              .reduce((sum, e) => sum + Number(e.amount), 0)
          : monthExpenses.reduce((sum, e) => sum + Number(e.amount), 0);
        const remaining = Number(b.amount) - spent;
        const percentage = b.amount > 0 ? Number(((spent / b.amount) * 100).toFixed(1)) : 0;
        return {
          ...b,
          category: b.category_id ? cats.get(b.category_id) || null : null,
          spent: Number(spent.toFixed(2)),
          remaining: Number(remaining.toFixed(2)),
          percentage,
          is_exceeded: spent > b.amount,
        };
      });
  },

  upsertBudget(payload) {
    const db = readDb();
    const user = requireSessionUser(db);
    const categoryId = payload.category_id || null;
    if (categoryId) {
      const cat = db.categories.find(
        (c) => c.id === categoryId && c.user_id === user.id && c.type === 'expense'
      );
      if (!cat) throw new Error('Selected expense category does not exist.');
    }
    const existing = db.budgets.find(
      (b) =>
        b.user_id === user.id &&
        b.month === payload.month &&
        (b.category_id || null) === categoryId
    );
    const now = new Date().toISOString();
    if (existing) {
      existing.amount = Number(Number(payload.amount).toFixed(2));
      existing.updated_at = now;
    } else {
      db.budgets.push({
        id: createId('bdg'),
        user_id: user.id,
        category_id: categoryId,
        month: payload.month,
        amount: Number(Number(payload.amount).toFixed(2)),
        created_at: now,
        updated_at: now,
      });
    }
    evaluateBudgetAlerts(db, user, payload.month);
    writeDb(db);
    return { saved: true };
  },

  deleteBudget(id) {
    const db = readDb();
    const user = requireSessionUser(db);
    db.budgets = db.budgets.filter((b) => !(b.id === id && b.user_id === user.id));
    writeDb(db);
    return { deleted: true };
  },

  getDashboardSummary() {
    const db = readDb();
    const user = requireSessionUser(db);
    const expenses = db.expenses.filter((e) => e.user_id === user.id);
    const income = db.income.filter((i) => i.user_id === user.id);
    const cats = new Map(db.categories.filter((c) => c.user_id === user.id).map((c) => [c.id, c]));

    const totalIncome = income.reduce((sum, i) => sum + Number(i.amount), 0);
    const totalExpenses = expenses.reduce((sum, e) => sum + Number(e.amount), 0);
    const balance = totalIncome - totalExpenses;

    const monthlyMap = new Map();
    for (const inc of income) {
      const m = inc.income_date.slice(0, 7);
      const entry = monthlyMap.get(m) || { month: m, income: 0, expenses: 0 };
      entry.income += Number(inc.amount);
      monthlyMap.set(m, entry);
    }
    for (const exp of expenses) {
      const m = exp.expense_date.slice(0, 7);
      const entry = monthlyMap.get(m) || { month: m, income: 0, expenses: 0 };
      entry.expenses += Number(exp.amount);
      monthlyMap.set(m, entry);
    }
    const monthlySeries = Array.from(monthlyMap.values()).sort((a, b) =>
      a.month.localeCompare(b.month)
    );

    const catTotals = new Map();
    for (const exp of expenses) {
      const cat = cats.get(exp.category_id);
      const key = cat ? cat.name : 'Uncategorized';
      const existing = catTotals.get(key) || {
        name: key,
        value: 0,
        color: cat?.color || '#6366f1',
      };
      existing.value += Number(exp.amount);
      catTotals.set(key, existing);
    }

    const recent = [
      ...expenses.map((e) => ({
        id: e.id,
        kind: 'expense',
        title: e.description || cats.get(e.category_id)?.name || 'Expense',
        category: cats.get(e.category_id)?.name || 'Expense',
        amount: e.amount,
        date: e.expense_date,
      })),
      ...income.map((i) => ({
        id: i.id,
        kind: 'income',
        title: i.source || cats.get(i.category_id)?.name || 'Income',
        category: cats.get(i.category_id)?.name || 'Income',
        amount: i.amount,
        date: i.income_date,
      })),
    ]
      .sort((a, b) => b.date.localeCompare(a.date))
      .slice(0, 6);

    const unreadNotifications = db.notifications.filter(
      (n) => n.user_id === user.id && !n.is_read
    ).length;

    return {
      total_income: Number(totalIncome.toFixed(2)),
      total_expenses: Number(totalExpenses.toFixed(2)),
      balance: Number(balance.toFixed(2)),
      transaction_count: expenses.length + income.length,
      unread_notifications: unreadNotifications,
      monthly_series: monthlySeries,
      category_breakdown: Array.from(catTotals.values()),
      recent_transactions: recent,
    };
  },

  getReports({ start_date = '', end_date = '', category_id = '' } = {}) {
    const db = readDb();
    const user = requireSessionUser(db);
    const cats = new Map(db.categories.filter((c) => c.user_id === user.id).map((c) => [c.id, c]));

    let expenses = db.expenses.filter((e) => e.user_id === user.id);
    let income = db.income.filter((i) => i.user_id === user.id);

    if (start_date) {
      expenses = expenses.filter((e) => e.expense_date >= start_date);
      income = income.filter((i) => i.income_date >= start_date);
    }
    if (end_date) {
      expenses = expenses.filter((e) => e.expense_date <= end_date);
      income = income.filter((i) => i.income_date <= end_date);
    }
    if (category_id) {
      expenses = expenses.filter((e) => e.category_id === category_id);
      income = income.filter((i) => i.category_id === category_id);
    }

    const totalExpenses = expenses.reduce((s, e) => s + Number(e.amount), 0);
    const totalIncome = income.reduce((s, i) => s + Number(i.amount), 0);

    const rows = [
      ...expenses.map((e) => ({
        id: e.id,
        type: 'expense',
        date: e.expense_date,
        category_name: cats.get(e.category_id)?.name || 'Expense',
        category_color: cats.get(e.category_id)?.color || '#f43f5e',
        description: e.description || '—',
        amount: Number(e.amount),
      })),
      ...income.map((i) => ({
        id: i.id,
        type: 'income',
        date: i.income_date,
        category_name: cats.get(i.category_id)?.name || 'Income',
        category_color: cats.get(i.category_id)?.color || '#10b981',
        description: i.source || i.description || '—',
        amount: Number(i.amount),
      })),
    ].sort((a, b) => b.date.localeCompare(a.date));

    return {
      total_income: Number(totalIncome.toFixed(2)),
      total_expenses: Number(totalExpenses.toFixed(2)),
      net_savings: Number((totalIncome - totalExpenses).toFixed(2)),
      items: rows,
    };
  },

  listNotifications() {
    const db = readDb();
    const user = requireSessionUser(db);
    return db.notifications.filter((n) => n.user_id === user.id).slice(0, 20);
  },

  markNotificationRead(id) {
    const db = readDb();
    const user = requireSessionUser(db);
    const item = db.notifications.find((n) => n.id === id && n.user_id === user.id);
    if (item) item.is_read = true;
    writeDb(db);
    return { updated: true };
  },

  getAiInsights(question = '') {
    const summary = this.getDashboardSummary();
    if (summary.transaction_count === 0) {
      return {
        source: 'rule-based-fallback',
        summary: 'No financial transactions recorded yet. Add income or expenses to unlock personalized spending insights.',
        patterns: [],
        suggestions: ['Set up a monthly budget in the Budget page before logging expenses.'],
        answer: question
          ? 'You have no recorded income or expenses yet, so there is no spending data to analyze.'
          : null,
      };
    }
    const topCategory = [...summary.category_breakdown].sort((a, b) => b.value - a.value)[0];
    const savingsRate =
      summary.total_income > 0
        ? (((summary.total_income - summary.total_expenses) / summary.total_income) * 100).toFixed(1)
        : '0.0';

    const baseSummary = `Your net balance is ${summary.balance.toFixed(2)} with an estimated savings rate of ${savingsRate}%.`;
    return {
      source: 'rule-based-fallback',
      summary: baseSummary,
      patterns: topCategory
        ? [
            `Highest expense category is ${topCategory.name} (${topCategory.value.toFixed(2)}).`,
          ]
        : [],
      suggestions: [
        summary.balance < 0
          ? 'Expenses currently exceed income. Review discretionary categories in Reports.'
          : 'Consider allocating 20% of your net balance into a dedicated savings goal.',
      ],
      answer: question
        ? topCategory
          ? `${baseSummary} Highest spending category is ${topCategory.name} (${topCategory.value.toFixed(2)}).`
          : baseSummary
        : null,
    };
  },
};

function sanitizeUser(user) {
  const { password_hash, ...safe } = user;
  return safe;
}

function paginate(items, page, pageSize) {
  const total = items.length;
  const total_pages = Math.max(1, Math.ceil(total / pageSize));
  const current = Math.min(Math.max(1, page), total_pages);
  const start = (current - 1) * pageSize;
  return {
    items: items.slice(start, start + pageSize),
    total,
    page: current,
    page_size: pageSize,
    total_pages,
  };
}
