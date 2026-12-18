import React from 'react';
import { cn } from '../../utils/cn';

const ACCENT_TOP = {
  none: '',
  indigo: 'border-t-4 border-t-indigo-500',
  emerald: 'border-t-4 border-t-emerald-500',
  rose: 'border-t-4 border-t-rose-500',
  sky: 'border-t-4 border-t-sky-500',
  amber: 'border-t-4 border-t-amber-500',
  violet: 'border-t-4 border-t-violet-500',
  teal: 'border-t-4 border-t-teal-500',
};

export function Card({ children, accent = 'none', className = '', ...props }) {
  return (
    <div
      className={cn(
        'rounded-xl border border-slate-200/80 bg-white text-slate-900 shadow-card',
        ACCENT_TOP[accent] || '',
        className
      )}
      {...props}
    >
      {children}
    </div>
  );
}

export function CardHeader({ children, className = '' }) {
  return <div className={cn('flex flex-col space-y-1.5 p-5 pb-3', className)}>{children}</div>;
}

export function CardTitle({ children, className = '' }) {
  return (
    <h3 className={cn('text-base font-semibold tracking-tight text-slate-900', className)}>
      {children}
    </h3>
  );
}

export function CardDescription({ children, className = '' }) {
  return <p className={cn('text-sm text-slate-500', className)}>{children}</p>;
}

export function CardContent({ children, className = '' }) {
  return <div className={cn('p-5 pt-2', className)}>{children}</div>;
}
