import type { Task } from '../types/task';

type OverdueTaskListProps = {
  tasks: Task[];
};

export default function OverdueTaskList({ tasks }: OverdueTaskListProps) {
  return (
    <section className="mb-8" aria-labelledby="overdue-heading">
      <div className="mb-3 flex items-center justify-between gap-3">
        <h2 id="overdue-heading" className="text-lg font-semibold">Overdue tasks</h2>
        <span className="rounded-full bg-red-100 px-3 py-1 text-sm font-medium text-red-800 dark:bg-red-950/50 dark:text-red-200">
          {tasks.length} overdue
        </span>
      </div>
      {tasks.length === 0 ? (
        <p className="rounded-lg border border-dashed border-gray-300 bg-gray-50 p-4 text-sm text-gray-500 dark:border-gray-700 dark:bg-gray-800/50 dark:text-gray-400">
          No overdue tasks.
        </p>
      ) : (
        <ul className="space-y-2">
          {tasks.map((task) => (
            <li key={task.id} className="rounded-lg border border-red-200 bg-red-50 px-4 py-3 dark:border-red-900 dark:bg-red-950/30">
              <p className="font-medium">{task.title}</p>
              <p className="mt-1 text-sm text-red-800 dark:text-red-200">
                Due {task.due_date?.slice(0, 10)} · {task.status.replace('_', ' ')}
              </p>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
