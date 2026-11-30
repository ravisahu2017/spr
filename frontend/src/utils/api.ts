import { ApiErrorPayload } from "@/models/models";

const PUBLIC_API_URL =
  process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";
const INTERNAL_API_URL =
  process.env.INTERNAL_API_URL ?? PUBLIC_API_URL;

export class ApiError extends Error {
  status: number;

  constructor(message: string, status: number) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

class ApiService {
  private getBaseUrl(): string {
    return typeof window === "undefined" ? INTERNAL_API_URL : PUBLIC_API_URL;
  }

  getHeaders(extraHeaders?: HeadersInit): Headers {
    const headers = new Headers(extraHeaders);
    if (!headers.has("Content-Type")) {
      headers.set("Content-Type", "application/json");
    }

    if (typeof window !== "undefined") {
      const sessionToken = window.localStorage.getItem("session_token");
      const userName = window.localStorage.getItem("user_name");
      if (sessionToken) {
        headers.set("Authorization", `Bearer ${sessionToken}`);
        headers.set("X-Session-Token", sessionToken);
      }
      if (userName) {
        headers.set("X-User-Name", userName);
      }
    }

    return headers;
  }

  async request<T>(path: string, init: RequestInit = {}): Promise<T> {
    const url = `${this.getBaseUrl()}${path.startsWith("/") ? path : `/${path}`}`;
    const headers =
      init.body instanceof FormData
        ? new Headers(init.headers)
        : this.getHeaders(init.headers);

    const response = await fetch(url, {
      ...init,
      headers,
      credentials: "include",
    });

    if (!response.ok) {
      let detail = `Request failed (${response.status})`;
      try {
        const body = (await response.json()) as ApiErrorPayload;
        detail = body.detail ?? body.message ?? detail;
      } catch {
        // Non-JSON error body
      }
      throw new ApiError(detail, response.status);
    }

    if (response.status === 204) {
      return undefined as T;
    }

    return (await response.json()) as T;
  }

  get<T>(path: string, init?: RequestInit): Promise<T> {
    return this.request<T>(path, { ...init, method: "GET" });
  }

  post<T>(path: string, body?: unknown, init?: RequestInit): Promise<T> {
    return this.request<T>(path, {
      ...init,
      method: "POST",
      body: body instanceof FormData ? body : JSON.stringify(body ?? {}),
    });
  }

  patch<T>(path: string, body?: unknown, init?: RequestInit): Promise<T> {
    return this.request<T>(path, {
      ...init,
      method: "PATCH",
      body: JSON.stringify(body ?? {}),
    });
  }

  delete<T>(path: string, init?: RequestInit): Promise<T> {
    return this.request<T>(path, { ...init, method: "DELETE" });
  }
}

export const backendApi = new ApiService();
