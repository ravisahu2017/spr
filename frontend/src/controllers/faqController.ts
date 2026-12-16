import {
  CreateFaqPayload,
  FaqItem,
  FaqModule,
  UpdateFaqPayload,
} from "@/models/models";
import { backendApi } from "@/utils/api";

function serverHeaders(sessionToken?: string): HeadersInit | undefined {
  if (!sessionToken) return undefined;
  return {
    Authorization: `Bearer ${sessionToken}`,
    "X-Session-Token": sessionToken,
  };
}

export async function fetchFaqs(
  filters?: {
    q?: string;
    module?: FaqModule;
    includeInactive?: boolean;
  },
  sessionToken?: string
): Promise<FaqItem[]> {
  const params = new URLSearchParams();
  if (filters?.q) params.set("q", filters.q);
  if (filters?.module) params.set("module", filters.module);
  if (filters?.includeInactive) params.set("include_inactive", "true");
  const qs = params.toString();
  const path = qs ? `/api/v1/faqs?${qs}` : "/api/v1/faqs";

  return backendApi.get<FaqItem[]>(path, {
    headers: serverHeaders(sessionToken),
    cache: "no-store",
  });
}

export async function createFaq(payload: CreateFaqPayload): Promise<FaqItem> {
  return backendApi.post<FaqItem>("/api/v1/faqs", payload);
}

export async function updateFaq(
  faqId: number,
  payload: UpdateFaqPayload
): Promise<FaqItem> {
  return backendApi.patch<FaqItem>(`/api/v1/faqs/${faqId}`, payload);
}
