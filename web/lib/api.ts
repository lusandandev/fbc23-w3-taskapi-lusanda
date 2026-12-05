type FastApiValidationIssue = {
  field?: string;
  message?: string;
  loc?: Array<string | number>;
  msg?: string;
};

type ApiErrorPayload = {
  detail?: string | FastApiValidationIssue[] | Record<string, unknown>;
  error?: string;
  fields?: Record<string, string>;
};

export class ApiClientError extends Error {
  constructor(
    message: string,
    public readonly status: number,
    public readonly fields: Record<string, string> = {},
  ) {
    super(message);
    this.name = 'ApiClientError';
  }
}

const readApiError = (payload: ApiErrorPayload, status: number) => {
  const fields: Record<string, string> = { ...(payload.fields ?? {}) };
  const detail = payload.detail;

  if (Array.isArray(detail)) {
    for (const issue of detail) {
      const field = issue.field ?? issue.loc?.filter((part) => part !== 'body').join('.');
      const message = issue.message ?? issue.msg;
      if (field && message) fields[field] = message;
    }
  }

  const message =
    (typeof detail === 'string' && detail) ||
    payload.error ||
    (Array.isArray(detail) && detail[0]?.message) ||
    (Array.isArray(detail) && detail[0]?.msg) ||
    (status === 401 ? 'Your session has expired. Please sign in again.' : 'The request failed.');

  return { message, fields };
};

export const apiRequest = async <T>(
  endpoint: string,
  options: RequestInit = {},
  token?: string | null,
): Promise<T> => {
  let response: Response;
  const headers = new Headers(options.headers);

  if (options.body && !headers.has('Content-Type')) {
    headers.set('Content-Type', 'application/json');
  }
  if (token) headers.set('Authorization', `Bearer ${token}`);

  try {
    response = await fetch(`/api${endpoint}`, {
      ...options,
      headers,
    });
  } catch {
    throw new ApiClientError('Network error connecting to the API.', 0);
  }

  if (response.status === 204) return undefined as T;

  let payload: unknown;
  try {
    payload = await response.json();
  } catch {
    throw new ApiClientError('The API returned an unreadable response.', response.status);
  }

  if (!response.ok) {
    const parsed = readApiError((payload ?? {}) as ApiErrorPayload, response.status);
    throw new ApiClientError(parsed.message, response.status, parsed.fields);
  }

  return payload as T;
};
