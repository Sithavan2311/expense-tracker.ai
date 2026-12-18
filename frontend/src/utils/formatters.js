export const CURRENCIES = [
  { code: 'USD', label: 'USD ($)' },
  { code: 'INR', label: 'INR (₹)' },
  { code: 'EUR', label: 'EUR (€)' },
  { code: 'GBP', label: 'GBP (£)' },
  { code: 'AED', label: 'AED (د.إ)' },
  { code: 'JPY', label: 'JPY (¥)' },
  { code: 'AUD', label: 'AUD (A$)' },
  { code: 'CAD', label: 'CAD (C$)' },
  { code: 'SGD', label: 'SGD (S$)' },
  { code: 'NZD', label: 'NZD (NZ$)' },
  { code: 'CHF', label: 'CHF (CHF)' },
  { code: 'CNY', label: 'CNY (¥)' },
  { code: 'HKD', label: 'HKD (HK$)' },
  { code: 'SEK', label: 'SEK (kr)' },
  { code: 'NOK', label: 'NOK (kr)' },
  { code: 'DKK', label: 'DKK (kr)' },
  { code: 'PLN', label: 'PLN (zł)' },
  { code: 'THB', label: 'THB (฿)' },
  { code: 'MYR', label: 'MYR (RM)' },
  { code: 'IDR', label: 'IDR (Rp)' },
  { code: 'PHP', label: 'PHP (₱)' },
  { code: 'ZAR', label: 'ZAR (R)' },
  { code: 'BRL', label: 'BRL (R$)' },
  { code: 'MXN', label: 'MXN (MX$)' },
  { code: 'TRY', label: 'TRY (₺)' },
  { code: 'SAR', label: 'SAR (SR)' },
  { code: 'QAR', label: 'QAR (QR)' },
  { code: 'KWD', label: 'KWD (KD)' },
  { code: 'LKR', label: 'LKR (Rs)' },
  { code: 'BDT', label: 'BDT (৳)' },
  { code: 'NPR', label: 'NPR (Rs)' },
  { code: 'PKR', label: 'PKR (Rs)' },
  { code: 'KRW', label: 'KRW (₩)' },
  { code: 'VND', label: 'VND (₫)' },
];

const CURRENCY_SYMBOLS = {
  USD: '$',
  INR: '₹',
  EUR: '€',
  GBP: '£',
  AED: 'AED ',
  JPY: '¥',
  AUD: 'A$',
  CAD: 'C$',
  SGD: 'S$',
  NZD: 'NZ$',
  CHF: 'CHF ',
  CNY: '¥',
  HKD: 'HK$',
  SEK: 'kr ',
  NOK: 'kr ',
  DKK: 'kr ',
  PLN: 'zł ',
  THB: '฿',
  MYR: 'RM',
  IDR: 'Rp',
  PHP: '₱',
  ZAR: 'R',
  BRL: 'R$',
  MXN: 'MX$',
  TRY: '₺',
  SAR: 'SR ',
  QAR: 'QR ',
  KWD: 'KD ',
  LKR: 'Rs ',
  BDT: '৳',
  NPR: 'Rs ',
  PKR: 'Rs ',
  KRW: '₩',
  VND: '₫',
};

export function formatCurrency(amount, currency = 'USD') {
  const numeric = Number(amount) || 0;
  const symbol = CURRENCY_SYMBOLS[currency] || '$';
  try {
    return new Intl.NumberFormat('en-US', {
      style: 'currency',
      currency,
      minimumFractionDigits: 2,
      maximumFractionDigits: 2,
    }).format(numeric);
  } catch {
    return `${symbol}${numeric.toFixed(2)}`;
  }
}

export function formatDate(dateString) {
  if (!dateString) return '—';
  const parsed = new Date(`${dateString}T00:00:00`);
  if (Number.isNaN(parsed.getTime())) return dateString;
  return parsed.toLocaleDateString('en-US', {
    year: 'numeric',
    month: 'short',
    day: 'numeric',
  });
}

export function getCurrentMonth() {
  const now = new Date();
  const year = now.getFullYear();
  const month = String(now.getMonth() + 1).padStart(2, '0');
  return `${year}-${month}`;
}

export function getTodayISO() {
  const now = new Date();
  const year = now.getFullYear();
  const month = String(now.getMonth() + 1).padStart(2, '0');
  const day = String(now.getDate()).padStart(2, '0');
  return `${year}-${month}-${day}`;
}
