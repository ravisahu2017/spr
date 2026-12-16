import {
  BuyerKycItem,
  BuyerKycUpsertPayload,
  BuyerPaymentCreatePayload,
  BuyerPaymentItem,
  DemandTriggerSummary,
  ProjectCollectionBoard,
} from "@/models/models";
import { backendApi } from "@/utils/api";

function serverHeaders(sessionToken?: string): HeadersInit | undefined {
  if (!sessionToken) return undefined;
  return {
    Authorization: `Bearer ${sessionToken}`,
    "X-Session-Token": sessionToken,
  };
}

export async function fetchProjectCollectionsBoard(
  projectId: number,
  sessionToken?: string
): Promise<ProjectCollectionBoard> {
  return backendApi.get<ProjectCollectionBoard>(
    `/api/v1/collections/projects/${projectId}`,
    {
      headers: serverHeaders(sessionToken),
      cache: "no-store",
    }
  );
}

export async function upsertBuyerKyc(
  projectId: number,
  payload: BuyerKycUpsertPayload
): Promise<BuyerKycItem> {
  return backendApi.post<BuyerKycItem>(
    `/api/v1/collections/projects/${projectId}/buyers`,
    payload
  );
}

export async function runProjectDemandTrigger(
  projectId: number
): Promise<DemandTriggerSummary> {
  return backendApi.post<DemandTriggerSummary>(
    `/api/v1/collections/projects/${projectId}/run-demand-trigger`
  );
}

export async function downloadDemandLetterPdf(
  demandId: number,
  demandNumber: string
): Promise<void> {
  return backendApi.downloadFile(
    `/api/v1/collections/demand-letters/${demandId}/pdf`,
    `DemandLetter-${demandNumber}.pdf`
  );
}

export async function recordBuyerPayment(
  projectId: number,
  payload: BuyerPaymentCreatePayload
): Promise<BuyerPaymentItem> {
  return backendApi.post<BuyerPaymentItem>(
    `/api/v1/collections/projects/${projectId}/payments`,
    payload
  );
}

export async function downloadPaymentReceiptPdf(
  paymentId: number,
  receiptNumber: string
): Promise<void> {
  return backendApi.downloadFile(
    `/api/v1/collections/payments/${paymentId}/receipt.pdf`,
    `Receipt-${receiptNumber}.pdf`
  );
}
