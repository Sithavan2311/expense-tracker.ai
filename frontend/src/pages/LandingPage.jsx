import React from 'react';
import { Link } from 'react-router-dom';
import {
  TrendingUp,
  TrendingDown,
  PiggyBank,
  BarChart3,
  Sparkles,
  ShieldCheck,
  ArrowRight,
} from 'lucide-react';
import { Button } from '../components/ui/Button';
import { Card, CardContent, CardHeader, CardTitle } from '../components/ui/Card';
import { BrandMark } from '../components/BrandMark';

const FEATURES = [
  {
    title: 'Track Income & Expenses',
    desc: 'Color-coded ledgers with instant search, category filters, merchant tracking, and split expenses with friends.',
    icon: TrendingUp,
    accent: 'emerald',
    iconBg: 'bg-emerald-100 text-emerald-600',
  },
  {
    title: 'Smart Monthly Budgets',
    desc: 'Live progress bars with early threshold warnings and overrun alerts.',
    icon: PiggyBank,
    accent: 'amber',
    iconBg: 'bg-amber-100 text-amber-600',
  },
  {
    title: 'Visual Financial Reports',
    desc: 'Interactive monthly comparisons, category splits, and CSV report exports.',
    icon: BarChart3,
    accent: 'teal',
    iconBg: 'bg-teal-100 text-teal-600',
  },
  {
    title: 'AI Spending Insights',
    desc: 'Read-only pattern analysis and personalized savings tips without risking your data.',
    icon: Sparkles,
    accent: 'violet',
    iconBg: 'bg-violet-100 text-violet-600',
  },
  {
    title: 'Strict Data Isolation',
    desc: 'JWT authentication, password policies, and per-user PostgreSQL isolation.',
    icon: ShieldCheck,
    accent: 'sky',
    iconBg: 'bg-sky-100 text-sky-600',
  },
  {
    title: 'Custom Categories',
    desc: '41 ready categories for business, freelancers, students and travel — flights, trains, buses, groceries, electricity & water bills, and EMIs.',
    icon: TrendingDown,
    accent: 'rose',
    iconBg: 'bg-rose-100 text-rose-600',
  },
];

export function LandingPage() {
  return (
    <div className="min-h-screen bg-gradient-to-b from-slate-950 via-indigo-950 to-slate-900 text-white">
      <header className="mx-auto flex max-w-6xl items-center justify-between px-6 py-5">
        <Link to="/" className="flex items-center gap-2.5 text-white" aria-label="Expense Tracker home">
          <BrandMark className="h-8 w-8 shrink-0 brightness-0 invert" />
          <span className="text-xl font-bold tracking-tight">Expense Tracker</span>
        </Link>
        <div className="flex items-center gap-3">
          <Link to="/login">
            <Button variant="ghost" className="text-slate-200 hover:bg-white/10 hover:text-white">
              Sign In
            </Button>
          </Link>
          <Link to="/register">
            <Button variant="primary">Get Started</Button>
          </Link>
        </div>
      </header>

      <section className="mx-auto max-w-6xl px-6 pb-16 pt-14 text-center">
        <span className="inline-flex items-center gap-2 rounded-full border border-indigo-400/30 bg-indigo-500/15 px-4 py-1.5 text-xs font-semibold text-indigo-200">
          <Sparkles className="h-3.5 w-3.5 text-amber-300" />
          Your money, clearly organized
        </span>
        <h1 className="mx-auto mt-6 max-w-3xl text-4xl font-extrabold tracking-tight sm:text-5xl lg:text-6xl">
          Expense Tracker: Take Control of Every{' '}
          <span className="bg-gradient-to-r from-emerald-400 via-sky-400 to-rose-400 bg-clip-text text-transparent">
            Rupee & Dollar
          </span>
        </h1>
        <p className="mx-auto mt-5 max-w-2xl text-base text-slate-300 sm:text-lg">
          A free expense tracker app for India and worldwide — track expenses and monitor income,
          enforce budgets, split expenses with friends, and uncover AI-powered spending insights in
          34 currencies including INR (₹).
        </p>

        <div className="mt-8 flex flex-wrap items-center justify-center gap-4">
          <Link to="/register">
            <Button size="lg" variant="emerald">
              Create Free Account
              <ArrowRight className="h-4 w-4" />
            </Button>
          </Link>
          <Link to="/login">
            <Button
              size="lg"
              variant="outline"
              className="border-slate-700 bg-slate-900/70 text-white hover:bg-slate-800 hover:text-white"
            >
              Sign In to Dashboard
            </Button>
          </Link>
        </div>
      </section>

      <section className="mx-auto max-w-6xl px-6 pb-20">
        <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
          {FEATURES.map(({ title, desc, icon: Icon, accent, iconBg }) => (
            <Card key={title} accent={accent} className="bg-white/95 text-slate-900">
              <CardHeader className="flex flex-row items-center gap-3 space-y-0">
                <div className={`flex h-10 w-10 items-center justify-center rounded-xl ${iconBg}`}>
                  <Icon className="h-5 w-5" />
                </div>
                <CardTitle>{title}</CardTitle>
              </CardHeader>
              <CardContent>
                <p className="text-sm leading-relaxed text-slate-600">{desc}</p>
              </CardContent>
            </Card>
          ))}
        </div>
      </section>

      <footer className="border-t border-slate-800/80">
        <div className="mx-auto flex max-w-6xl items-center px-6 py-5">
          <Link to="/" className="flex items-center gap-2 text-sm font-semibold text-slate-200">
            <BrandMark className="h-6 w-6 shrink-0 brightness-0 invert" />
            Expense Tracker
          </Link>
        </div>
      </footer>
    </div>
  );
}
