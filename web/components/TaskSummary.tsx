import type { TaskSummary as TaskSummaryData } from '../types/task';

type TaskSummaryProps = {
  summary: TaskSummaryData | null;
};

const summaryItems = [
  { key: 'todo', label: 'To do' },
  { key: 'in_progress', label: 'In progress' },
  { key: 'done', label: 'Done' },
  { key: 'overdue', label: 'Overdue' },
  { key: 'total', label: 'Total tasks' },
] as const;

export default function TaskSummary({ summary }: TaskSummaryProps) {
  return (
    <section className="mb-8" aria-labelledby="task-summary-heading">
      <h2 id="task-summary-heading" className="mb-3 text-lg font-semibold">Task summary</h2>
      <div className="grid grid-cols-2 gap-3 sm:grid-cols-5">
        {summaryItems.map((item) => (
          <div key={item.key} className="rounded-lg border border-gray-200 bg-white p-4 shadow-sm dark:border-gray-700 dark:bg-gray-800">
            <p className="text-sm text-gray-500 dark:text-gray-400">{item.label}</p>
            <p className="mt-1 text-2xl font-bold tabular-nums" aria-live="polite">
              {summary ? summary[item.key] : '—'}
            </p>
          </div>
        ))}
      </div>
    </section>
  );
}
