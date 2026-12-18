import React from 'react';
import { cn } from '../../utils/cn';

export function Table({ children, className = '' }) {
  return (
    <div className="w-full overflow-x-auto rounded-xl border border-slate-200 bg-white">
      <table className={cn('w-full caption-bottom text-sm text-left', className)}>{children}</table>
    </div>
  );
}

export function TableHeader({ children, className = '' }) {
  return <thead className={cn('bg-slate-50/80 border-b border-slate-200', className)}>{children}</thead>;
}

export function TableBody({ children, className = '' }) {
  return <tbody className={cn('divide-y divide-slate-100', className)}>{children}</tbody>;
}

export function TableRow({ children, className = '' }) {
  return <tr className={cn('transition-colors hover:bg-slate-50/70', className)}>{children}</tr>;
}

export function TableHead({ children, className = '' }) {
  return (
    <th
      className={cn(
        'px-4 py-3 text-xs font-semibold uppercase tracking-wider text-slate-500',
        className
      )}
    >
      {children}
    </th>
  );
}

export function TableCell({ children, className = '' }) {
  return <td className={cn('px-4 py-3.5 align-middle text-slate-700', className)}>{children}</td>;
}
