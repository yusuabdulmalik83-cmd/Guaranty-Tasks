import type { ApiErrorBody } from "@/types";

const BASE_URL = import.meta.env.VITE_API_URL;

const ACCESS_TOKEN_KEY = "gt_access_token";
const REFRESH_TOKEN_KEY = "gt_refresh_token";

export const tokenStorage = {
  getAccess: () => localStorage.getItem(ACCESS_TOKEN_KEY),
  getRefresh: () => localStorage.getItem(REFRESH_TOKEN_KEY),
  set: (access: string, refresh: string) => {
    localStorage.setItem(ACCESS_TOKEN_KEY, access);
    localStorage.setItem(REFRESH_TOKEN_KEY, refresh);
  },
  setAccess: (access: string) => localStorage.setItem(ACCESS_TOKEN_KEY, access),
  clear: () => {
    localStorage.removeItem(ACCESS_TOKEN_KEY);
    localStorage.removeItem(REFRESH_TOKEN_KEY);
  },
};

function extractErrorMessages(value: unknown): string[] {
  if (typeof value === "string") return [value];
  if (Array.isArray(value)) return value.flatMap(extractErrorMessages);
  if (value && typeof value === "object") {
    return Object.values(value as Record<string, unknown>).flatMap(extractErrorMessages);
  }
  return [];
}

export class ApiError extends Error {
  status: number;
  code?: string;
  body: ApiErrorBody;

  constructor(status: number, body: ApiErrorBody) {
    const fieldMessages = Object.entries(body)
      .filter(([key]) => key !== "error" && key !== "detail")
      .flatMap(([, value]) => extractErrorMessages(value));

    const message =
      typeof body.error?.message === "string"
        ? body.error.message
        : body.detail ||
          (body.error?.message
            ? extractErrorMessages(body.error.message).join(" ")
            : "") ||
          fieldMessages.join(" ") ||
          "Something went wrong. Please try again.";

    super(message);
    this.status = status;
    this.code = body.error?.code;
    this.body = body;
  }
}

interface RequestOptions {
  method?: "GET" | "POST" | "PATCH" | "PUT" | "DELETE";
  body?: unknown;
  isFormData?: boolean;
  skipAuth?: boolean;
  /** Internal: prevents infinite refresh loops. */
  _retried?: boolean;
}

let refreshPromise: Promise<string> | null = null;

async function refreshAccessToken(): Promise<string> {
  const refresh = tokenStorage.getRefresh();
  if (!refresh) throw new ApiError(401, { detail: "Not authenticated." });

  // Multiple concurrent 401s should trigger exactly one refresh call, not
  // one per failed request — every caller awaits the same in-flight promise.
  if (!refreshPromise) {
    refreshPromise = fetch(`${BASE_URL}/auth/token/refresh/`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ refresh }),
    })
      .then(async (res) => {
        if (!res.ok) {
          tokenStorage.clear();
          throw new ApiError(res.status, await res.json().catch(() => ({})));
        }
        const data = await res.json();
        tokenStorage.set(data.access, data.refresh ?? refresh);
        return data.access as string;
      })
      .finally(() => {
        refreshPromise = null;
      });
  }
  return refreshPromise;
}

export async function apiRequest<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const { method = "GET", body, isFormData = false, skipAuth = false, _retried = false } = options;

  const headers: Record<string, string> = {};
  if (!isFormData) headers["Content-Type"] = "application/json";

  const access = tokenStorage.getAccess();
  if (access && !skipAuth) headers["Authorization"] = `Bearer ${access}`;

  const response = await fetch(`${BASE_URL}${path}`, {
    method,
    headers,
    body: body === undefined ? undefined : isFormData ? (body as FormData) : JSON.stringify(body),
  });

  if (response.status === 401 && !skipAuth && !_retried) {
    try {
      await refreshAccessToken();
      return apiRequest<T>(path, { ...options, _retried: true });
    } catch {
      tokenStorage.clear();
      window.location.href = "/login";
      throw new ApiError(401, { detail: "Session expired. Please log in again." });
    }
  }

  if (response.status === 204 || response.status === 205) {
    return undefined as T;
  }

  const data = await response.json().catch(() => ({}));
  if (!response.ok) throw new ApiError(response.status, data);
  return data as T;
}

export const api = {
  get: <T>(path: string) => apiRequest<T>(path),
  post: <T>(path: string, body?: unknown) => apiRequest<T>(path, { method: "POST", body }),
  postPublic: <T>(path: string, body?: unknown) => apiRequest<T>(path, { method: "POST", body, skipAuth: true }),
  patch: <T>(path: string, body?: unknown) => apiRequest<T>(path, { method: "PATCH", body }),
  put: <T>(path: string, body?: unknown) => apiRequest<T>(path, { method: "PUT", body }),
  postForm: <T>(path: string, body: FormData) => apiRequest<T>(path, { method: "POST", body, isFormData: true }),
};
