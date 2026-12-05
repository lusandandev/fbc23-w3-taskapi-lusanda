export type TaskStatus = 'todo' | 'in_progress' | 'done';

export type Task = {
  id: number;
  title: string;
  description: string | null;
  due_date: string | null;
  status: TaskStatus;
  user_id: number;
};

export type TaskFilter = 'all' | TaskStatus;

export type TaskInput = {
  title: string;
  description: string | null;
  due_date: string | null;
};

export type TaskPageResponse = {
  tasks: Task[];
  total: number;
};

export type TaskSummary = {
  todo: number;
  in_progress: number;
  done: number;
  overdue: number;
  total: number;
};
