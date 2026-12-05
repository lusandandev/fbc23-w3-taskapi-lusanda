type PaginationProps = {
  total: number;
  limit: number;
  offset: number;
  page: number;
  totalPages: number;
  onPageChange: (page: number) => void;
  onPageSizeChange: (limit: number) => void;
};

export default function Pagination({
  total,
  limit,
  offset,
  page,
  totalPages,
  onPageChange,
  onPageSizeChange,
}: PaginationProps) {
  const firstItem = total === 0 ? 0 : offset + 1;
  const lastItem = Math.min(offset + limit, total);

  return (
    <nav className="mt-5 flex flex-col gap-3 rounded-lg border border-gray-200 bg-white p-4 dark:border-gray-700 dark:bg-gray-800 sm:flex-row sm:items-center sm:justify-between" aria-label="Task pagination">
      <p className="text-sm text-gray-600 dark:text-gray-300" aria-live="polite">
        Showing {firstItem}–{lastItem} of {total} tasks
      </p>
      <div className="flex flex-wrap items-center gap-3">
        <label htmlFor="page-size" className="text-sm">Rows per page:</label>
        <select
          id="page-size"
          value={limit}
          onChange={(event) => onPageSizeChange(Number(event.target.value))}
          className="rounded border border-gray-300 bg-white px-2 py-1.5 text-sm dark:border-gray-600 dark:bg-gray-700"
        >
          <option value={5}>5</option>
          <option value={10}>10</option>
          <option value={20}>20</option>
          <option value={50}>50</option>
        </select>
        <button
          type="button"
          onClick={() => onPageChange(page - 1)}
          disabled={page <= 1}
          className="rounded border border-gray-300 px-3 py-1.5 text-sm disabled:cursor-not-allowed disabled:opacity-40 dark:border-gray-600"
        >
          Previous
        </button>
        <span className="text-sm" aria-current="page">Page {page} of {totalPages}</span>
        <button
          type="button"
          onClick={() => onPageChange(page + 1)}
          disabled={page >= totalPages}
          className="rounded border border-gray-300 px-3 py-1.5 text-sm disabled:cursor-not-allowed disabled:opacity-40 dark:border-gray-600"
        >
          Next
        </button>
      </div>
    </nav>
  );
}
