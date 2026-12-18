import { describe, expect, it } from 'vitest';
import {
  MAX_AMOUNT,
  MAX_DESCRIPTION_LENGTH,
  validateAmount,
  validateCategoryName,
  validateDate,
  validateDescription,
  validateEmail,
  validateMonth,
  validatePassword,
} from '../utils/validators';

describe('Validators (Positive, Negative, Boundary)', () => {
  it('TC-FE-01: validates valid and invalid emails', () => {
    expect(validateEmail('sithavan@example.com')).toBe('');
    expect(validateEmail('')).toBe('Email is required.');
    expect(validateEmail('bad-email')).toBe('Please enter a valid email address.');
  });

  it('TC-FE-02: enforces strong password security policy', () => {
    expect(validatePassword('Strong@123')).toBe('');
    expect(validatePassword('short1A!')).toBe('');
    expect(validatePassword('weak')).toBe('Password must be at least 8 characters.');
    expect(validatePassword('alllower1!')).toBe('Password must include an uppercase letter.');
    expect(validatePassword('NoNumber!!')).toBe('Password must include a number.');
    expect(validatePassword('NoSymbol123')).toBe('Password must include a special character.');
  });

  it('TC-FE-03: validates positive, zero, negative, and max boundary amounts', () => {
    expect(validateAmount('25.50')).toBe('');
    expect(validateAmount('0')).toBe('Amount must be greater than zero.');
    expect(validateAmount('-10')).toBe('Amount must be greater than zero.');
    expect(validateAmount(String(MAX_AMOUNT))).toBe('');
    expect(validateAmount('1000000000')).toContain('cannot exceed');
    expect(validateAmount('10.999')).toBe('Amount can have at most 2 decimal places.');
  });

  it('TC-FE-04: validates calendar dates and blocks invalid or future dates', () => {
    expect(validateDate('2026-02-28')).toBe('');
    expect(validateDate('2026-02-30')).toBe('Date is invalid.');
    expect(validateDate('1995-01-01')).toBe('Date must be year 2000 or later.');
    expect(validateDate('2099-01-01')).toBe('Date cannot be in the future.');
  });

  it('TC-FE-05: enforces max description length and category/month bounds', () => {
    expect(validateDescription('a'.repeat(MAX_DESCRIPTION_LENGTH))).toBe('');
    expect(validateDescription('a'.repeat(MAX_DESCRIPTION_LENGTH + 1))).toContain('must not exceed');
    expect(validateCategoryName('Food')).toBe('');
    expect(validateCategoryName('A')).toBe('Category name must be at least 2 characters.');
    expect(validateMonth('2026-12')).toBe('');
    expect(validateMonth('2026-13')).toBe('Month must be in YYYY-MM format.');
  });
});
