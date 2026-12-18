export const MAX_AMOUNT = 999999999.99;
export const MAX_DESCRIPTION_LENGTH = 255;

export function validateEmail(email) {
  const trimmed = String(email || '').trim();
  if (!trimmed) return 'Email is required.';
  const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
  if (!emailRegex.test(trimmed)) return 'Please enter a valid email address.';
  return '';
}

export function validatePassword(password) {
  const value = String(password || '');
  if (!value) return 'Password is required.';
  if (value.length < 8) return 'Password must be at least 8 characters.';
  if (!/[A-Z]/.test(value)) return 'Password must include an uppercase letter.';
  if (!/[a-z]/.test(value)) return 'Password must include a lowercase letter.';
  if (!/[0-9]/.test(value)) return 'Password must include a number.';
  if (!/[^A-Za-z0-9]/.test(value)) return 'Password must include a special character.';
  return '';
}

export function validateFullName(name) {
  const trimmed = String(name || '').trim();
  if (!trimmed) return 'Full name is required.';
  if (trimmed.length < 2) return 'Full name must be at least 2 characters.';
  if (trimmed.length > 100) return 'Full name must not exceed 100 characters.';
  return '';
}

export function validateAmount(amount) {
  if (amount === '' || amount === null || amount === undefined) {
    return 'Amount is required.';
  }
  const num = Number(amount);
  if (Number.isNaN(num)) return 'Amount must be a valid number.';
  if (num <= 0) return 'Amount must be greater than zero.';
  if (num > MAX_AMOUNT) return `Amount cannot exceed ${MAX_AMOUNT.toLocaleString()}.`;
  if (!/^\d+(\.\d{1,2})?$/.test(String(amount).trim())) {
    return 'Amount can have at most 2 decimal places.';
  }
  return '';
}

export function validateDate(dateStr, { allowFuture = false } = {}) {
  if (!dateStr) return 'Date is required.';
  if (!/^\d{4}-\d{2}-\d{2}$/.test(dateStr)) return 'Date must be in YYYY-MM-DD format.';
  const [y, m, d] = dateStr.split('-').map(Number);
  const dt = new Date(Date.UTC(y, m - 1, d));
  if (
    dt.getUTCFullYear() !== y ||
    dt.getUTCMonth() !== m - 1 ||
    dt.getUTCDate() !== d
  ) {
    return 'Date is invalid.';
  }
  if (y < 2000) return 'Date must be year 2000 or later.';
  if (!allowFuture) {
    const now = new Date();
    const todayStr = `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, '0')}-${String(now.getDate()).padStart(2, '0')}`;
    if (dateStr > todayStr) return 'Date cannot be in the future.';
  }
  return '';
}

export function validateDescription(description) {
  const value = String(description || '').trim();
  if (value.length > MAX_DESCRIPTION_LENGTH) {
    return `Description must not exceed ${MAX_DESCRIPTION_LENGTH} characters.`;
  }
  return '';
}

export function validateCategoryName(name) {
  const trimmed = String(name || '').trim();
  if (!trimmed) return 'Category name is required.';
  if (trimmed.length < 2) return 'Category name must be at least 2 characters.';
  if (trimmed.length > 50) return 'Category name must not exceed 50 characters.';
  return '';
}

export function validateMonth(monthStr) {
  if (!monthStr) return 'Month is required.';
  if (!/^\d{4}-(0[1-9]|1[0-2])$/.test(monthStr)) {
    return 'Month must be in YYYY-MM format.';
  }
  return '';
}
