const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000/api/v1';

const STORAGE_MODE = import.meta.env.VITE_STORAGE_MODE || (import.meta.env.PROD ? 'api' : 'auto');
const TOKEN_KEY = 'expense_tracker_jwt_token';
const REQUEST_TIMEOUT_MS = 10000;

export function getStoredToken() {
  return localStorage.getItem(TOKEN_KEY) || '';
}

export function setStoredToken(accessToken) {
  if (accessToken) localStorage.setItem(TOKEN_KEY, accessToken);
  else localStorage.removeItem(TOKEN_KEY);
}

export function clearStoredTokens() {
  localStorage.removeItem(TOKEN_KEY);
}

export function isLocalPreviewOnly() {
  const token = getStoredToken();
  return STORAGE_MODE === 'local' || token.startsWith('local_');
}

export function isFallbackAllowed() {
  if (STORAGE_MODE === 'local') return true;
  if (STORAGE_MODE === 'api') return false;
  return !import.meta.env.PROD;
}

async function fetchWithTimeout(url, options) {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), REQUEST_TIMEOUT_MS);
  try {
    return await fetch(url, {
      ...options,
      credentials: 'include', // Sends HttpOnly refresh cookie securely on auth endpoints
      signal: controller.signal,
    });
  } catch (err) {
    if (err.name === 'AbortError') {
      const timeoutErr = new Error('Request timed out. Please try again.');
      timeoutErr.isNetworkError = false;
      throw timeoutErr;
    }
    const netErr = new Error('Backend API is unreachable. Please check your connection.');
    netErr.isNetworkError = true;
    throw netErr;
  } finally {
    clearTimeout(timer);
  }
}

async function tryRefreshAccessToken() {
  const current = getStoredToken();
  if (!current || current.startsWith('local_')) return false;
  try {
    const res = await fetchWithTimeout(`${API_BASE_URL}/auth/refresh`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
    });
    if (!res.ok) return false;
    const data = await res.json();
    if (data?.access_token) {
      setStoredToken(data.access_token);
      return true;
    }
    return false;
  } catch {
    return false;
  }
}

/**
 * Execute an HTTP request against the FastAPI backend with timeout & HttpOnly cookie refresh retry.
 */
export async function apiRequest(path, options = {}, _retried = false) {
  const token = getStoredToken();
  const headers = {
    'Content-Type': 'application/json',
    ...(token ? { Authorization: `Bearer ${token}` } : {}),
    ...(options.headers || {}),
  };

  const response = await fetchWithTimeout(`${API_BASE_URL}${path}`, {
    ...options,
    headers,
  });

  if (response.status === 401 && !_retried && !path.startsWith('/auth/')) {
    const refreshed = await tryRefreshAccessToken();
    if (refreshed) {
      return apiRequest(path, options, true);
    }
  }

  let data = null;
  try {
    data = await response.json();
  } catch {
    data = null;
  }

  if (!response.ok) {
    const rawDetail = data?.detail ?? data?.message;
    let message = `Request failed (${response.status})`;
    if (typeof rawDetail === 'string') {
      message = rawDetail;
    } else if (Array.isArray(rawDetail)) {
      const formatted = rawDetail
        .map((item) => (item?.msg || '').replace(/^Value error,\s*/i, ''))
        .filter(Boolean)
        .join(' ');
      if (formatted) message = formatted;
    }
    const apiErr = new Error(message);
    apiErr.status = response.status;
    throw apiErr;
  }

  return data;
}
