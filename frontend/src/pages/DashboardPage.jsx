import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  TrendingUp,
  TrendingDown,
  Wallet,
  Activity,
  Sparkles,
  Plus,
} from 'lucide-react';
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  CartesianGrid,
  PieChart,
  Pie,
  Cell,
} from 'recharts';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../context/ToastContext';
import { dashboardService } from '../services/financeService';
import { CURRENCIES, formatCurrency, formatDate } from '../utils/formatters';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '../components/ui/Card';
import { Button } from '../components/ui/Button';
import { Badge } from '../components/ui/Badge';
import { Alert, EmptyState, Spinner } from '../components/ui/Alert';
import { Input, Select } from '../components/ui/Input';

export function DashboardPage() {
  const { user, updateProfile } = useAuth();
  const { showToast } = useToast();
  const [currencySaving, setCurrencySaving] = useState(false);
  const [summary, setSummary] = useState(null);
  const [insights, setInsights] = useState(null);
  const [question, setQuestion] = useState('');
  const [askingAi, setAskingAi] = useState(false);
  const [aiError, setAiError] = useState('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    let active = true;
    async function load() {
      setLoading(true);
      setError('');
      try {
        const [sumRes, aiRes] = await Promise.all([
          dashboardService.getSummary(),
          dashboardService.getAiInsights(),
        ]);
        if (active) {
          setSummary(sumRes);
          setInsights(aiRes);
        }
      } catch (err) {
        if (active) setError(err.message || 'Failed to load dashboard.');
      } finally {
        if (active) setLoading(false);
      }
    }
    load();
    return () => {
      active = false;
    };
  }, []);

  async function handleCurrencyChange(e) {
    const currency = e.target.value;
    if (!currency || currency === user?.currency) return;
    setCurrencySaving(true);
    try {
      await updateProfile({ currency });
      showToast(`Currency changed to ${currency}.`);
    } catch (err) {
      showToast(err.message || 'Could not change currency.', 'error');
    } finally {
      setCurrencySaving(false);
    }
  }

  async function handleAskAi(e) {
    e.preventDefault();
    const trimmed = question.trim();
    if (trimmed.length < 3) {
      setAiError('Please enter at least 3 characters.');
      return;
    }
    setAiError('');
    setAskingAi(true);
    try {
      const res = await dashboardService.askAiQuestion(trimmed);
      setInsights(res);
    } catch (err) {
      setAiError(err.message || 'Could not generate AI answer.');
    } finally {
      setAskingAi(false);
    }
  }

  if (loading) return <Spinner label="Loading financial overview..." />;
  if (error) return <Alert variant="error" title="Dashboard Error" message={error} />;

  const kpis = [
    {
      label: 'Total Income',
      value: formatCurrency(summary?.total_income, user?.currency),
      accent: 'emerald',
      textColor: 'text-emerald-600',
      iconBg: 'bg-emerald-100 text-emerald-600',
      icon: TrendingUp,
    },
    {
      label: 'Total Expenses',
      value: formatCurrency(summary?.total_expenses, user?.currency),
      accent: 'rose',
      textColor: 'text-rose-600',
      iconBg: 'bg-rose-100 text-rose-600',
      icon: TrendingDown,
    },
    {
      label: 'Net Balance',
      value: formatCurrency(summary?.balance, user?.currency),
      accent: 'sky',
      textColor: summary?.balance >= 0 ? 'text-sky-600' : 'text-rose-600',
      iconBg: 'bg-sky-100 text-sky-600',
      icon: Wallet,
    },
    {
      label: 'Transactions',
      value: String(summary?.transaction_count ?? 0),
      accent: 'indigo',
      textColor: 'text-indigo-600',
      iconBg: 'bg-indigo-100 text-indigo-600',
      icon: Activity,
    },
  ];

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900">
            Welcome, {user?.full_name}
          </h1>
          <p className="text-sm text-slate-500">Real-time snapshot of your income, expenses, and balance</p>
        </div>
        <div className="flex flex-wrap items-end gap-2">
          <div>
            <label htmlFor="dashboard-currency" className="mb-1 block text-xs font-medium text-slate-500">
              Currency
            </label>
            <Select
              id="dashboard-currency"
              className="w-36"
              value={user?.currency || 'USD'}
              onChange={handleCurrencyChange}
              disabled={currencySaving}
              aria-label="Display currency"
            >
              {CURRENCIES.map((c) => (
                <option key={c.code} value={c.code}>
                  {c.label}
                </option>
              ))}
            </Select>
          </div>
          <Link to="/income">
            <Button variant="emerald" size="sm">
              <Plus className="h-4 w-4" />
              Add Income
            </Button>
          </Link>
          <Link to="/expenses">
            <Button variant="rose" size="sm">
              <Plus className="h-4 w-4" />
              Add Expense
            </Button>
          </Link>
        </div>
      </div>

      {/* KPI Cards */}
      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        {kpis.map(({ label, value, accent, textColor, iconBg, icon: Icon }) => (
          <Card key={label} accent={accent}>
            <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
              <CardTitle className="text-sm font-medium text-slate-500">{label}</CardTitle>
              <div className={`flex h-9 w-9 items-center justify-center rounded-xl ${iconBg}`}>
                <Icon className="h-4 w-4" />
              </div>
            </CardHeader>
            <CardContent>
              <p className={`text-2xl font-bold ${textColor}`}>{value}</p>
            </CardContent>
          </Card>
        ))}
      </div>

      {/* AI Insights Banner */}
      {insights && (
        <Card className="border-violet-200 bg-gradient-to-r from-violet-50 via-indigo-50 to-sky-50">
          <CardHeader className="pb-2">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <Sparkles className="h-5 w-5 text-violet-600" />
                <CardTitle className="text-violet-950">AI Financial Insights</CardTitle>
              </div>
              <Badge variant="violet">Read-Only Analysis</Badge>
            </div>
          </CardHeader>
          <CardContent className="space-y-3 text-sm text-slate-700">
            <p className="font-medium text-slate-900">{insights.summary}</p>
            {insights.patterns?.map((p, idx) => (
              <p key={idx} className="text-indigo-800">• {p}</p>
            ))}
            {insights.suggestions?.map((s, idx) => (
              <p key={idx} className="text-teal-800">• Tip: {s}</p>
            ))}
            {insights.answer && (
              <div className="rounded-xl border border-violet-200 bg-white/80 p-3 text-slate-800">
                <strong className="text-violet-700">Advisor Answer:</strong> {insights.answer}
              </div>
            )}
            <form onSubmit={handleAskAi} className="flex flex-col gap-2 pt-1 sm:flex-row">
              <Input
                placeholder="Ask about your spending, savings, or budgets..."
                value={question}
                onChange={(e) => setQuestion(e.target.value)}
                aria-label="Ask AI financial advisor"
              />
              <Button type="submit" variant="primary" size="md" disabled={askingAi}>
                {askingAi ? 'Analyzing...' : 'Ask AI'}
              </Button>
            </form>
            {aiError && <p className="text-xs font-medium text-rose-600">{aiError}</p>}
          </CardContent>
        </Card>
      )}

      {/* Charts */}
      <div className="grid gap-6 lg:grid-cols-2">
        <Card accent="teal">
          <CardHeader>
            <CardTitle>Monthly Income vs Expenses</CardTitle>
            <CardDescription>Track cash flow trends across months</CardDescription>
          </CardHeader>
          <CardContent>
            {summary?.monthly_series?.length ? (
              <div className="h-64 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={summary.monthly_series}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                    <XAxis dataKey="month" fontSize={12} />
                    <YAxis fontSize={12} />
                    <Tooltip />
                    <Bar dataKey="income" name="Income" fill="#10b981" radius={[6, 6, 0, 0]} />
                    <Bar dataKey="expenses" name="Expenses" fill="#f43f5e" radius={[6, 6, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            ) : (
              <EmptyState
                title="No monthly data yet"
                description="Add your first income or expense to see monthly trends."
              />
            )}
          </CardContent>
        </Card>

        <Card accent="violet">
          <CardHeader>
            <CardTitle>Expense Breakdown by Category</CardTitle>
            <CardDescription>Where your money goes</CardDescription>
          </CardHeader>
          <CardContent>
            {summary?.category_breakdown?.length ? (
              <div className="h-64 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <PieChart>
                    <Pie
                      data={summary.category_breakdown}
                      dataKey="value"
                      nameKey="name"
                      cx="50%"
                      cy="50%"
                      outerRadius={85}
                      label
                    >
                      {summary.category_breakdown.map((entry, idx) => (
                        <Cell key={idx} fill={entry.color || '#6366f1'} />
                      ))}
                    </Pie>
                    <Tooltip />
                  </PieChart>
                </ResponsiveContainer>
              </div>
            ) : (
              <EmptyState
                title="No expense categories recorded"
                description="Log an expense to visualize category distribution."
              />
            )}
          </CardContent>
        </Card>
      </div>

      {/* Recent Activity */}
      <Card>
        <CardHeader className="flex flex-row items-center justify-between">
          <div>
            <CardTitle>Recent Activity</CardTitle>
            <CardDescription>Your latest income and expense entries</CardDescription>
          </div>
          <Link to="/reports">
            <Button variant="outline" size="sm">
              View All Reports
            </Button>
          </Link>
        </CardHeader>
        <CardContent>
          {summary?.recent_transactions?.length ? (
            <div className="divide-y divide-slate-100">
              {summary.recent_transactions.map((tx) => (
                <div key={tx.id} className="flex items-center justify-between py-3">
                  <div>
                    <p className="text-sm font-semibold text-slate-900">{tx.title}</p>
                    <p className="text-xs text-slate-500">
                      {tx.category} • {formatDate(tx.date)}
                    </p>
                  </div>
                  <span
                    className={`text-sm font-bold ${
                      tx.kind === 'income' ? 'text-emerald-600' : 'text-rose-600'
                    }`}
                  >
                    {tx.kind === 'income' ? '+' : '-'}
                    {formatCurrency(tx.amount, tx.currency || user?.currency)}
                  </span>
                </div>
              ))}
            </div>
          ) : (
            <EmptyState
              title="No transactions yet"
              description="Your recent income and expenses will appear here once recorded."
            />
          )}
        </CardContent>
      </Card>
    </div>
  );
}
