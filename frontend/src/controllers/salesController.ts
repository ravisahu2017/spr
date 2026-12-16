import {
  CostSheetCreatePayload,
  CostSheetItem,
  PaymentPlanTemplateCreatePayload,
  PaymentPlanTemplateItem,
  UnitPaymentScheduleItem,
  UnitSalesDetail,
} from "@/models/models";
import { ApiError, backendApi } from "@/utils/api";

const PUBLIC_API_URL =
  process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

function serverHeaders(sessionToken?: string): HeadersInit | undefined {
  if (!sessionToken) return undefined;
  return {
    Authorization: `Bearer ${sessionToken}`,
    "X-Session-Token": sessionToken,
  };
}

export async function fetchUnitSalesDetail(
  unitId: number,
  sessionToken?: string
): Promise<UnitSalesDetail> {
  return backendApi.get<UnitSalesDetail>(`/api/v1/sales/units/${unitId}`, {
    headers: serverHeaders(sessionToken),
    cache: "no-store",
  });
}

export async function createUnitCostSheet(
  unitId: number,
  payload: CostSheetCreatePayload
): Promise<CostSheetItem> {
  return backendApi.post<CostSheetItem>(
    `/api/v1/sales/units/${unitId}/cost-sheets`,
    payload
  );
}

export async function downloadCostSheetPdf(
  costSheetId: number,
  quoteNumber: string
): Promise<void> {
  const headers = backendApi.getHeaders(undefined, true);
  headers.delete("Content-Type");

  const response = await fetch(
    `${PUBLIC_API_URL}/api/v1/sales/cost-sheets/${costSheetId}/pdf`,
    {
      headers,
      credentials: "include",
    }
  );
  if (!response.ok) {
    throw new ApiError(
      `Failed to download Cost Sheet PDF (${response.status})`,
      response.status
    );
  }
  const blob = await response.blob();
  const objectUrl = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = objectUrl;
  link.download = `CostSheet-${quoteNumber}.pdf`;
  document.body.appendChild(link);
  link.click();
  link.remove();
  URL.revokeObjectURL(objectUrl);
}

export async function fetchPaymentPlanTemplates(
  sessionToken?: string
): Promise<PaymentPlanTemplateItem[]> {
  return backendApi.get<PaymentPlanTemplateItem[]>(
    "/api/v1/sales/payment-plans",
    {
      headers: serverHeaders(sessionToken),
      cache: "no-store",
    }
  );
}

export async function createPaymentPlanTemplate(
  payload: PaymentPlanTemplateCreatePayload
): Promise<PaymentPlanTemplateItem> {
  return backendApi.post<PaymentPlanTemplateItem>(
    "/api/v1/sales/payment-plans",
    payload
  );
}

export async function deletePaymentPlanTemplate(
  templateId: number
): Promise<void> {
  return backendApi.delete<void>(`/api/v1/sales/payment-plans/${templateId}`);
}

export async function assignUnitPaymentSchedule(
  unitId: number,
  payload: {
    template_id: number;
    cost_sheet_id: number;
    booking_date?: string | null;
  }
): Promise<UnitPaymentScheduleItem[]> {
  return backendApi.post<UnitPaymentScheduleItem[]>(
    `/api/v1/sales/units/${unitId}/payment-schedule`,
    payload
  );
}
