import { API_BASE_URL } from "../config/env";

const ACCESS_TOKEN_STORAGE_KEY = "learnlab.access_token";

export class ApiError extends Error {
  constructor(
    message: string,
    public readonly code: string,
    public readonly status: number,
  ) {
    super(message);
    this.name = "ApiError";
  }
}

export function getStoredAccessToken(): string | null {
  return localStorage.getItem(ACCESS_TOKEN_STORAGE_KEY);
}

export function setStoredAccessToken(token: string | null): void {
  if (token) {
    localStorage.setItem(ACCESS_TOKEN_STORAGE_KEY, token);
  } else {
    localStorage.removeItem(ACCESS_TOKEN_STORAGE_KEY);
  }
}

interface ErrorEnvelope {
  error: { code: string; message: string; details: Record<string, unknown> };
}

export async function apiFetch<TResponse>(
  path: string,
  options: { method?: string; body?: unknown } = {},
): Promise<TResponse> {
  const token = getStoredAccessToken();
  const correlationId = crypto.randomUUID();

  const response = await fetch(`${API_BASE_URL}${path}`, {
    method: options.method ?? "GET",
    headers: {
      "Content-Type": "application/json",
      "x-correlation-id": correlationId,
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
    },
    body: options.body !== undefined ? JSON.stringify(options.body) : undefined,
  });

  if (!response.ok) {
    const envelope = (await response.json()) as ErrorEnvelope;
    if (response.status === 401) {
      setStoredAccessToken(null);
      if (window.location.pathname !== "/login") {
        window.location.assign("/login");
      }
    }
    throw new ApiError(envelope.error.message, envelope.error.code, response.status);
  }

  return (await response.json()) as TResponse;
}
