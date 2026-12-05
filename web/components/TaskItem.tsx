import type { Task, TaskStatus } from '../types/task';

type TaskItemProps = {
  task: Task;
  onStatusChange: (taskId: number, status: TaskStatus) => void;
  onEdit: (task: Task) => void;
  onDelete: (taskId: number) => void;
};

const statusLabels: Record<TaskStatus, string> = {
  todo: 'To do',
  in_progress: 'In progress',
  done: 'Done',
};

export default function TaskItem({ task, onStatusChange, onEdit, onDelete }: TaskItemProps) {
  const handleDelete = () => {
    if (window.confirm('Are you sure you want to delete this task?')) onDelete(task.id);
  };

  return (
    <li className="flex flex-col justify-between gap-4 rounded-lg border border-gray-200 bg-white p-5 shadow-sm transition-opacity dark:border-gray-700 dark:bg-gray-800 sm:flex-row sm:items-start">
      <div className="min-w-0 flex-1">
        <h3 className={`break-words text-lg font-semibold ${task.status === 'done' ? 'text-gray-500 line-through dark:text-gray-400' : ''}`}>
          {task.title}
        </h3>
        {task.description && (
          <p className="mt-1 whitespace-pre-wrap break-words text-gray-600 dark:text-gray-300">{task.description}</p>
        )}
        {task.due_date && (
          <p className="mt-2 text-sm font-medium text-gray-500 dark:text-gray-400">
            Due: {task.due_date.slice(0, 10)}
          </p>
        )}
        <div className="mt-3 flex flex-wrap items-center gap-2">
          <label htmlFor={`task-status-${task.id}`} className="text-sm font-medium">Status:</label>
          <select
            id={`task-status-${task.id}`}
            value={task.status}
            onChange={(event) => onStatusChange(task.id, event.target.value as TaskStatus)}
            className="rounded border border-gray-300 bg-white px-2 py-1 text-sm dark:border-gray-600 dark:bg-gray-700"
          >
            {(Object.keys(statusLabels) as TaskStatus[]).map((status) => (
              <option key={status} value={status} disabled={task.status === 'done' && status === 'todo'}>{statusLabels[status]}</option>
            ))}
          </select>
        </div>
      </div>
      <div className="flex gap-2 sm:w-24 sm:flex-col">
        <button
          type="button"
          onClick={() => onEdit(task)}
          className="flex-1 rounded border border-gray-300 bg-gray-100 px-3 py-1.5 text-sm font-medium hover:bg-gray-200 dark:border-gray-600 dark:bg-gray-700 dark:hover:bg-gray-600"
          aria-label={`Edit task “${task.title}”`}
        >
          Edit
        </button>
        <button
          type="button"
          onClick={handleDelete}
          className="flex-1 rounded border border-red-200 bg-red-50 px-3 py-1.5 text-sm font-medium text-red-700 hover:bg-red-100 dark:border-red-900 dark:bg-red-950/40 dark:text-red-300 dark:hover:bg-red-950"
          aria-label={`Delete task “${task.title}”`}
        >
          Delete
        </button>
      </div>
    </li>
  );
}
