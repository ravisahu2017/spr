import {
  InternalRecipientGroup,
  NotificationCategory,
  NotificationChannelMode,
  NotificationDeliveryStatus,
  NotificationDispatchPayload,
  NotificationDispatchResponse,
  NotificationHubBoard,
  NotificationLogItem,
  NotificationRuleItem,
  NotificationRuleUpdatePayload,
  UserRole,
} from "@/models/models";
import { backendApi } from "@/utils/api";

function serverHeaders(sessionToken?: string): HeadersInit | undefined {
  if (!sessionToken) return undefined;
  return {
    Authorization: `Bearer ${sessionToken}`,
    "X-Session-Token": sessionToken,
  };
}

export const CHANNEL_MODE_META: Record<
  NotificationChannelMode,
  { label: string; shortLabel: string; description: string }
> = {
  spr_whatsapp_with_sms_fallback: {
    label: "Company WhatsApp (auto SMS if failed)",
    shortLabel: "SPR WA + SMS",
    description:
      "Sends officially from SPR Infra Homes WhatsApp and sends an SMS automatically if WhatsApp does not deliver.",
  },
  user_whatsapp: {
    label: "Your Own WhatsApp",
    shortLabel: "Your WhatsApp",
    description:
      "Opens a ready message in your own WhatsApp Web or phone app (free, zero API cost).",
  },
  sms: {
    label: "Direct SMS",
    shortLabel: "SMS",
    description: "Sends directly as a normal text SMS.",
  },
};

export const NOTIFICATION_CATEGORY_LABELS: Record<NotificationCategory, string> = {
  staff: "Staff & Access",
  construction: "Daily Site Work",
  inventory: "Site Material & Stock",
  contractors: "Contractors",
  vendors: "Material Suppliers",
  unit_sales: "Flats & Shops",
  collections: "Buyer Payments",
  documents: "Legal Documents",
};

export const INTERNAL_ROLE_LABELS: Record<UserRole, string> = {
  owner: "Owner",
  accounts_sales: "Accounts Member",
  project_owner: "Project Owner",
  site_engineer: "Site Engineer",
};

export async function fetchInternalRecipients(
  projectId?: number | null,
  sessionToken?: string
): Promise<InternalRecipientGroup[]> {
  const qs = projectId ? `?project_id=${projectId}` : "";
  return backendApi.get<InternalRecipientGroup[]>(
    `/api/v1/notifications/internal-recipients${qs}`,
    {
      headers: serverHeaders(sessionToken),
      cache: "no-store",
    }
  );
}

export async function fetchNotificationHubBoard(
  filters?: {
    projectId?: number;
    category?: NotificationCategory;
    channelMode?: NotificationChannelMode;
    status?: NotificationDeliveryStatus;
    search?: string;
  },
  sessionToken?: string
): Promise<NotificationHubBoard> {
  const params = new URLSearchParams();
  if (filters?.projectId) params.set("project_id", String(filters.projectId));
  if (filters?.category) params.set("category", filters.category);
  if (filters?.channelMode) params.set("channel_mode", filters.channelMode);
  if (filters?.status) params.set("status", filters.status);
  if (filters?.search) params.set("search", filters.search);
  const qs = params.toString();
  const path = qs
    ? `/api/v1/notifications/board?${qs}`
    : "/api/v1/notifications/board";
  return backendApi.get<NotificationHubBoard>(path, {
    headers: serverHeaders(sessionToken),
    cache: "no-store",
  });
}

export async function fetchNotificationRules(
  category?: NotificationCategory,
  sessionToken?: string
): Promise<NotificationRuleItem[]> {
  const qs = category ? `?category=${category}` : "";
  return backendApi.get<NotificationRuleItem[]>(
    `/api/v1/notifications/rules${qs}`,
    {
      headers: serverHeaders(sessionToken),
      cache: "no-store",
    }
  );
}

export async function updateNotificationRule(
  ruleId: number,
  payload: NotificationRuleUpdatePayload
): Promise<NotificationRuleItem> {
  return backendApi.patch<NotificationRuleItem>(
    `/api/v1/notifications/rules/${ruleId}`,
    payload
  );
}

export async function fetchNotificationLogs(
  filters?: {
    projectId?: number;
    category?: NotificationCategory;
    channelMode?: NotificationChannelMode;
    status?: NotificationDeliveryStatus;
    search?: string;
    limit?: number;
  },
  sessionToken?: string
): Promise<NotificationLogItem[]> {
  const params = new URLSearchParams();
  if (filters?.projectId) params.set("project_id", String(filters.projectId));
  if (filters?.category) params.set("category", filters.category);
  if (filters?.channelMode) params.set("channel_mode", filters.channelMode);
  if (filters?.status) params.set("status", filters.status);
  if (filters?.search) params.set("search", filters.search);
  if (filters?.limit) params.set("limit", String(filters.limit));
  const qs = params.toString();
  const path = qs
    ? `/api/v1/notifications/logs?${qs}`
    : "/api/v1/notifications/logs";
  return backendApi.get<NotificationLogItem[]>(path, {
    headers: serverHeaders(sessionToken),
    cache: "no-store",
  });
}

export async function dispatchNotification(
  payload: NotificationDispatchPayload
): Promise<NotificationDispatchResponse> {
  return backendApi.post<NotificationDispatchResponse>(
    "/api/v1/notifications/dispatch",
    payload
  );
}

export async function resendNotificationLog(
  logId: number,
  channelMode?: NotificationChannelMode
): Promise<NotificationDispatchResponse> {
  return backendApi.post<NotificationDispatchResponse>(
    `/api/v1/notifications/logs/${logId}/resend`,
    channelMode ? { channel_mode: channelMode } : {}
  );
}
