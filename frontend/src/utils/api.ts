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

async function extractErrorDetail(
  response: Response,
  fallback: string
): Promise<string> {
  try {
    const body = (await response.json()) as ApiErrorPayload;
    if (typeof body.detail === "string" && body.detail.trim()) {
      return body.detail;
    }
    if (Array.isArray(body.detail) && body.detail.length > 0) {
      const formatted = body.detail
        .map((item) => {
          const field = item.loc?.filter((p) => p !== "body").join(".");
          if (field && item.msg) return `${field}: ${item.msg}`;
          return item.msg ?? "";
        })
        .filter(Boolean)
        .join("; ");
      if (formatted) return formatted;
    }
    if (typeof body.message === "string" && body.message.trim()) {
      return body.message;
    }
  } catch {
    // Non-JSON error body
  }
  return fallback;
}

class ApiService {
  private getBaseUrl(): string {
    return typeof window === "undefined" ? INTERNAL_API_URL : PUBLIC_API_URL;
  }

  getHeaders(extraHeaders?: HeadersInit, isFormData = false): Headers {
    const headers = new Headers(extraHeaders);
    if (!isFormData && !headers.has("Content-Type")) {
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
    const isFormData = init.body instanceof FormData;
    const headers = this.getHeaders(init.headers, isFormData);

    const response = await fetch(url, {
      ...init,
      headers,
      credentials: "include",
    });

    if (!response.ok) {
      const detail = await extractErrorDetail(
        response,
        `Request failed (${response.status})`
      );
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

  put<T>(path: string, body?: unknown, init?: RequestInit): Promise<T> {
    return this.request<T>(path, {
      ...init,
      method: "PUT",
      body: JSON.stringify(body ?? {}),
    });
  }

  delete<T>(path: string, init?: RequestInit): Promise<T> {
    return this.request<T>(path, { ...init, method: "DELETE" });
  }

  async downloadFile(path: string, filename: string): Promise<void> {
    const url = `${this.getBaseUrl()}${path.startsWith("/") ? path : `/${path}`}`;
    const headers = this.getHeaders(undefined, true);
    headers.delete("Content-Type");

    const response = await fetch(url, {
      headers,
      credentials: "include",
    });
    if (!response.ok) {
      const detail = await extractErrorDetail(
        response,
        `Download failed (${response.status})`
      );
      throw new ApiError(detail, response.status);
    }

    const blob = await response.blob();
    const objectUrl = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = objectUrl;
    link.download = filename;
    document.body.appendChild(link);
    link.click();
    link.remove();
    URL.revokeObjectURL(objectUrl);
  }
}

export const backendApi = new ApiService();
