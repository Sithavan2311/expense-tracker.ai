import React from 'react';
import { Pencil, Trash2 } from 'lucide-react';
import { formatCurrency, formatDate } from '../../utils/formatters';
import { Badge } from '../ui/Badge';
import { Button } from '../ui/Button';
import { Table, TableHeader, TableBody, TableRow, TableHead, TableCell } from '../ui/Table';
import { Pagination } from '../ui/Alert';

export function TransactionTable({
  items,
  mode,
  accent,
  dateField,
  currency,
  page,
  totalPages,
  onPageChange,
  onEdit,
  onDelete,
}) {
  return (
    <>
      <Table>
        <TableHeader>
          <TableRow>
            <TableHead>Date</TableHead>
            <TableHead>Category</TableHead>
            {mode === 'income' && <TableHead>Source</TableHead>}
            <TableHead>Description</TableHead>
            <TableHead className="text-right">Amount</TableHead>
            <TableHead className="text-right">Actions</TableHead>
          </TableRow>
        </TableHeader>
        <TableBody>
          {items.map((record) => (
            <TableRow key={record.id}>
              <TableCell className="whitespace-nowrap font-medium">
                {formatDate(record[dateField])}
              </TableCell>
              <TableCell>
                <Badge variant={accent === 'rose' ? 'rose' : 'emerald'}>
                  {record.category?.name || 'Uncategorized'}
                </Badge>
              </TableCell>
              {mode === 'income' && (
                <TableCell className="font-medium text-slate-900">
                  {record.source || '—'}
                </TableCell>
              )}
              <TableCell className="max-w-xs text-slate-500">
                <div className="truncate">{record.description || '—'}</div>
                {record.merchant && (
                  <div className="truncate text-xs text-slate-400">at {record.merchant}</div>
                )}
                {record.splits?.length > 0 && (
                  <div className="mt-1">
                    <Badge variant="indigo">
                      Split ×{record.splits.length} · You:{' '}
                      {formatCurrency(record.your_share ?? record.amount, record.currency || currency)}
                    </Badge>
                  </div>
                )}
              </TableCell>
              <TableCell
                className={`whitespace-nowrap text-right font-semibold ${
                  accent === 'rose' ? 'text-rose-600' : 'text-emerald-600'
                }`}
              >
                {accent === 'rose' ? '-' : '+'}
                {formatCurrency(record.amount, record.currency || currency)}
              </TableCell>
              <TableCell className="text-right">
                <div className="inline-flex gap-1">
                  <Button
                    variant="ghost"
                    size="icon"
                    aria-label={`Edit ${mode}`}
                    onClick={() => onEdit(record)}
                  >
                    <Pencil className="h-4 w-4 text-indigo-600" />
                  </Button>
                  <Button
                    variant="ghost"
                    size="icon"
                    aria-label={`Delete ${mode}`}
                    onClick={() => onDelete(record)}
                  >
                    <Trash2 className="h-4 w-4 text-rose-600" />
                  </Button>
                </div>
              </TableCell>
            </TableRow>
          ))}
        </TableBody>
      </Table>

      <Pagination page={page} totalPages={totalPages} onPageChange={onPageChange} />
    </>
  );
}
