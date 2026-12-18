import { useCallback, useEffect, useState } from 'react';
import { categoryService } from '../services/financeService';

/**
 * Custom hook encapsulating paginated transaction fetching, filtering, and category loading.
 */
export function useTransactions({ service, mode }) {
  const [items, setItems] = useState([]);
  const [categories, setCategories] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const [search, setSearch] = useState('');
  const [categoryFilter, setCategoryFilter] = useState('');
  const [page, setPage] = useState(1);
  const [totalPages, setTotalPages] = useState(1);
  const [totalCount, setTotalCount] = useState(0);

  const reload = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const [listRes, catRes] = await Promise.all([
        service.list({
          search,
          category_id: categoryFilter,
          page,
          page_size: 8,
        }),
        categoryService.list(mode),
      ]);
      setItems(listRes.items || []);
      setTotalPages(listRes.total_pages || 1);
      setTotalCount(listRes.total || 0);
      setCategories(catRes || []);
    } catch (err) {
      setError(err.message || `Failed to load ${mode} records.`);
    } finally {
      setLoading(false);
    }
  }, [service, search, categoryFilter, page, mode]);

  useEffect(() => {
    reload();
  }, [reload]);

  return {
    items,
    categories,
    loading,
    error,
    search,
    setSearch: (value) => {
      setSearch(value);
      setPage(1);
    },
    categoryFilter,
    setCategoryFilter: (value) => {
      setCategoryFilter(value);
      setPage(1);
    },
    page,
    setPage,
    totalPages,
    totalCount,
    reload,
  };
}
