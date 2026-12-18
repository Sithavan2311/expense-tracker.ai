import '@testing-library/jest-dom';

// Node 26 exposes an experimental localStorage global that can be undefined without --localstorage-file.
// Provide a standard Storage implementation for Vitest + jsdom tests.
const storageData = new Map();
const memoryStorage = {
  getItem: (key) => (storageData.has(String(key)) ? storageData.get(String(key)) : null),
  setItem: (key, value) => {
    storageData.set(String(key), String(value));
  },
  removeItem: (key) => {
    storageData.delete(String(key));
  },
  clear: () => {
    storageData.clear();
  },
  key: (index) => Array.from(storageData.keys())[index] ?? null,
  get length() {
    return storageData.size;
  },
};

Object.defineProperty(globalThis, 'localStorage', {
  value: memoryStorage,
  configurable: true,
  writable: true,
});

if (typeof window !== 'undefined') {
  Object.defineProperty(window, 'localStorage', {
    value: memoryStorage,
    configurable: true,
    writable: true,
  });
}

// Recharts ResponsiveContainer relies on ResizeObserver in browser environments.
if (typeof globalThis.ResizeObserver === 'undefined') {
  globalThis.ResizeObserver = class ResizeObserver {
    observe() {}
    unobserve() {}
    disconnect() {}
  };
}
