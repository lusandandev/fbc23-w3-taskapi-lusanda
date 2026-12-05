'use client';

import { useCallback, useEffect, useRef, useState } from 'react';
import { ApiClientError, apiRequest } from '../lib/api';
import type {
  Task,
  TaskFilter,
  TaskInput,
  TaskPageResponse,
  TaskStatus,
  TaskSummary,
} from '../types/task';

type UseTasksOptions = {
  token: string | null;
  onUnauthorized: () => void;
};

const DEFAULT_PAGE_SIZE = 10;

export const useTasks = ({ token, onUnauthorized }: UseTasksOptions) => {
  const [tasks, setTasks] = useState<Task[]>([]);
  const [overdueTasks, setOverdueTasks] = useState<Task[]>([]);
  const [summary, setSummary] = useState<TaskSummary | null>(null);
  const [filter, setFilterState] = useState<TaskFilter>('all');
  const [limit, setLimit] = useState(DEFAULT_PAGE_SIZE);
  const [offset, setOffset] = useState(0);
  const [total, setTotal] = useState(0);
  const [isLoading, setIsLoading] = useState(false);
  const [isSaving, setIsSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const latestRefreshId = useRef(0);

  const handleError = useCallback((caught: unknown) => {
    if (caught instanceof ApiClientError && caught.status === 401) {
      setTasks([]);
      setOverdueTasks([]);
      setSummary(null);
      setTotal(0);
      setError(null);
      onUnauthorized();
      return;
    }

    setError(caught instanceof Error ? caught.message : 'An unexpected error occurred.');
  }, [onUnauthorized]);

  const refreshTasks = useCallback(async (silent = false) => {
    const requestId = ++latestRefreshId.current;
    const isCurrent = () => requestId === latestRefreshId.current;

    if (!token) {
      setTasks([]);
      setTotal(0);
      setIsLoading(false);
      return;
    }

    if (!silent) setIsLoading(true);
    setError(null);

    const query = new URLSearchParams({ limit: String(limit), offset: String(offset) });
    if (filter !== 'all') query.set('status', filter);

    try {
      const result = await apiRequest<TaskPageResponse>(`/tasks?${query.toString()}`, {}, token);
      if (isCurrent()) {
        setTasks(result.tasks);
        setTotal(result.total);
      }
    } catch (caught) {
      if (isCurrent()) handleError(caught);
    } finally {
      if (!silent && isCurrent()) setIsLoading(false);
    }
  }, [filter, handleError, limit, offset, token]);

  const refreshOverview = useCallback(async () => {
    if (!token) {
      setSummary(null);
      setOverdueTasks([]);
      return;
    }

    try {
      const [nextSummary, nextOverdueTasks] = await Promise.all([
        apiRequest<TaskSummary>('/tasks/summary', {}, token),
        apiRequest<Task[]>('/tasks/overdue', {}, token),
      ]);
      setSummary(nextSummary);
      setOverdueTasks(nextOverdueTasks);
    } catch (caught) {
      handleError(caught);
    }
  }, [handleError, token]);

  useEffect(() => {
    if (!token) return;
    let ignore = false;
    Promise.resolve().then(() => {
      if (!ignore) void refreshTasks();
    });
    return () => {
      ignore = true;
    };
  }, [refreshTasks, token]);

  useEffect(() => {
    if (!token) return;
    let ignore = false;
    Promise.resolve().then(() => {
      if (!ignore) void refreshOverview();
    });
    return () => {
      ignore = true;
    };
  }, [refreshOverview, token]);

  const setFilter = useCallback((nextFilter: TaskFilter) => {
    setFilterState(nextFilter);
    setOffset(0);
  }, []);

  const goToPage = useCallback((page: number) => {
    setOffset(Math.max(0, (page - 1) * limit));
  }, [limit]);

  const changePageSize = useCallback((nextLimit: number) => {
    setLimit(nextLimit);
    setOffset(0);
  }, []);

  const refreshAll = useCallback(async () => {
    await Promise.all([refreshTasks(true), refreshOverview()]);
  }, [refreshOverview, refreshTasks]);

  const saveTask = useCallback(async (input: TaskInput, taskId?: number) => {
    if (!token) return;
    setIsSaving(true);
    setError(null);

    try {
      await apiRequest(taskId ? `/tasks/${taskId}` : '/tasks', {
        method: taskId ? 'PATCH' : 'POST',
        body: JSON.stringify(input),
      }, token);
      await refreshAll();
    } catch (caught) {
      handleError(caught);
      throw caught;
    } finally {
      setIsSaving(false);
    }
  }, [handleError, refreshAll, token]);

  const updateTaskStatus = useCallback(async (taskId: number, status: TaskStatus) => {
    if (!token) return;
    setError(null);

    try {
      await apiRequest(`/tasks/${taskId}`, {
        method: 'PATCH',
        body: JSON.stringify({ status }),
      }, token);
      await refreshAll();
    } catch (caught) {
      handleError(caught);
    }
  }, [handleError, refreshAll, token]);

  const deleteTask = useCallback(async (taskId: number) => {
    if (!token) return;
    setError(null);

    try {
      await apiRequest(`/tasks/${taskId}`, { method: 'DELETE' }, token);
      await refreshAll();
    } catch (caught) {
      handleError(caught);
    }
  }, [handleError, refreshAll, token]);

  const page = Math.floor(offset / limit) + 1;
  const totalPages = Math.max(1, Math.ceil(total / limit));

  return {
    tasks,
    overdueTasks,
    summary,
    filter,
    setFilter,
    limit,
    changePageSize,
    offset,
    total,
    page,
    totalPages,
    goToPage,
    isLoading,
    isSaving,
    error,
    setError,
    refreshTasks,
    saveTask,
    updateTaskStatus,
    deleteTask,
  };
};
