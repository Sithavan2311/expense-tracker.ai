import React, { useCallback, useEffect, useState } from 'react';
import { BarChart3, Download, Filter } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { categoryService, dashboardService } from '../services/financeService';
import { formatCurrency, formatDate } from '../utils/formatters';
import { Card, CardContent, CardHeader, CardTitle } from '../components/ui/Card';
import { Button } from '../components/ui/Button';
import { Input, Select, Label } from '../components/ui/Input';
import { Badge } from '../components/ui/Badge';
import { Table, TableHeader, TableBody, TableRow, TableHead, TableCell } from '../components/ui/Table';
import { Alert, EmptyState, Spinner } from '../components/ui/Alert';

export function ReportsPage() {
  const { user } = useAuth();
  const [filters, setFilters] = useState({ start_date: '', end_date: '', category_id: '' });
  const [categories, setCategories] = useState([]);
  const [report, setReport] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const loadReport = useCallback(async () => {
    if (filters.start_date && filters.end_date && filters.start_date > filters.end_date) {
      setError('Start date cannot be after end date.');
      return;
    }
    setLoading(true);
    setError('');
    try {
      const [repRes, catRes] = await Promise.all([
        dashboardService.getReports(filters),
        categoryService.list(),
      ]);
      setReport(repRes);
      setCategories(catRes || []);
    } catch (err) {
      setError(err.message || 'Failed to generate report.');
    } finally {
      setLoading(false);
    }
  }, [filters]);

  useEffect(() => {
    loadReport();
  }, [loadReport]);

  function handleExportCsv() {
    if (!report?.items?.length) return;
    const header = ['Date', 'Type', 'Category', 'Description', 'Amount'];
    const lines = report.items.map((row) => [
      row.date,
      row.type,
      `"${(row.category_name || '').replace(/"/g, '""')}"`,
      `"${(row.description || '').replace(/"/g, '""')}"`,
      row.amount.toFixed(2),
    ]);
    const csv = [header.join(','), ...lines.map((l) => l.join(','))].join('\n');
    const blob = new Blob([csv], { type: 'text/csv;charset=utf-8;' });
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.download = 'expense-tracker-report.csv';
    link.click();
    URL.revokeObjectURL(url);
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900">Financial Reports</h1>
          <p className="text-sm text-slate-500">Filter by date range or category and export CSV statements</p>
        </div>
        <Button
          variant="teal"
          disabled={!report?.items?.length}
          onClick={handleExportCsv}
        >
          <Download className="h-4 w-4" />
          Export CSV
        </Button>
      </div>

      <Card accent="teal">
        <CardHeader className="pb-2">
          <div className="flex items-center gap-2">
            <Filter className="h-4 w-4 text-teal-600" />
            <CardTitle className="text-sm">Report Filters</CardTitle>
          </div>
        </CardHeader>
        <CardContent>
          <div className="grid gap-4 sm:grid-cols-4">
            <div>
              <Label htmlFor="rep-start">Start Date</Label>
              <Input
                id="rep-start"
                type="date"
                value={filters.start_date}
                onChange={(e) => setFilters({ ...filters, start_date: e.target.value })}
              />
            </div>
            <div>
              <Label htmlFor="rep-end">End Date</Label>
              <Input
                id="rep-end"
                type="date"
                value={filters.end_date}
                onChange={(e) => setFilters({ ...filters, end_date: e.target.value })}
              />
            </div>
            <div>
              <Label htmlFor="rep-cat">Category</Label>
              <Select
                id="rep-cat"
                value={filters.category_id}
                onChange={(e) => setFilters({ ...filters, category_id: e.target.value })}
              >
                <option value="">All Categories</option>
                {categories.map((c) => (
                  <option key={c.id} value={c.id}>
                    {c.name} ({c.type})
                  </option>
                ))}
              </Select>
            </div>
            <div className="flex items-end">
              <Button
                variant="outline"
                className="w-full"
                onClick={() => setFilters({ start_date: '', end_date: '', category_id: '' })}
              >
                Reset Filters
              </Button>
            </div>
          </div>
        </CardContent>
      </Card>

      {error && <Alert variant="error" message={error} />}

      {loading ? (
        <Spinner label="Building report..." />
      ) : (
        <>
          <div className="grid gap-4 sm:grid-cols-3">
            <Card accent="emerald">
              <CardHeader className="pb-1">
                <CardTitle className="text-sm text-slate-500">Filtered Income</CardTitle>
              </CardHeader>
              <CardContent>
                <p className="text-2xl font-bold text-emerald-600">
                  {formatCurrency(report?.total_income, user?.currency)}
                </p>
              </CardContent>
            </Card>
            <Card accent="rose">
              <CardHeader className="pb-1">
                <CardTitle className="text-sm text-slate-500">Filtered Expenses</CardTitle>
              </CardHeader>
              <CardContent>
                <p className="text-2xl font-bold text-rose-600">
                  {formatCurrency(report?.total_expenses, user?.currency)}
                </p>
              </CardContent>
            </Card>
            <Card accent="sky">
              <CardHeader className="pb-1">
                <CardTitle className="text-sm text-slate-500">Net Savings</CardTitle>
              </CardHeader>
              <CardContent>
                <p
                  className={`text-2xl font-bold ${
                    (report?.net_savings ?? 0) >= 0 ? 'text-sky-600' : 'text-rose-600'
                  }`}
                >
                  {formatCurrency(report?.net_savings, user?.currency)}
                </p>
              </CardContent>
            </Card>
          </div>

          {!report?.items?.length ? (
            <EmptyState
              icon={BarChart3}
              title="No matching transactions"
              description="Adjust your date range or category filter to view matching financial activity."
            />
          ) : (
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>Date</TableHead>
                  <TableHead>Type</TableHead>
                  <TableHead>Category</TableHead>
                  <TableHead>Description</TableHead>
                  <TableHead className="text-right">Amount</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {report.items.map((row) => (
                  <TableRow key={row.id}>
                    <TableCell>{formatDate(row.date)}</TableCell>
                    <TableCell>
                      <Badge variant={row.type === 'income' ? 'emerald' : 'rose'}>
                        {row.type}
                      </Badge>
                    </TableCell>
                    <TableCell>{row.category_name}</TableCell>
                    <TableCell className="text-slate-500">{row.description}</TableCell>
                    <TableCell
                      className={`text-right font-semibold ${
                        row.type === 'income' ? 'text-emerald-600' : 'text-rose-600'
                      }`}
                    >
                      {row.type === 'income' ? '+' : '-'}
                      {formatCurrency(row.amount, user?.currency)}
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          )}
        </>
      )}
    </div>
  );
}
