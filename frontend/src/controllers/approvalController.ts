import {
  ApprovalBillKind,
  ApprovalQueueBoard,
  BatchApproveResult,
  BatchPayPayload,
  BatchPayResult,
} from "@/models/models";
import { backendApi } from "@/utils/api";

function serverHeaders(sessionToken?: string): HeadersInit | undefined {
  if (!sessionToken) return undefined;
  return {
    Authorization: `Bearer ${sessionToken}`,
    "X-Session-Token": sessionToken,
  };
}

export async function fetchPaymentApprovals(
  projectIds?: number[],
  sessionToken?: string
): Promise<ApprovalQueueBoard> {
  const qs =
    projectIds && projectIds.length > 0
      ? `?project_ids=${projectIds.join(",")}`
      : "";
  return backendApi.get<ApprovalQueueBoard>(`/api/v1/approvals/bills${qs}`, {
    headers: serverHeaders(sessionToken),
    cache: "no-store",
  });
}

export async function batchApproveBills(
  items: { bill_kind: ApprovalBillKind; bill_id: number }[]
): Promise<BatchApproveResult> {
  return backendApi.post<BatchApproveResult>("/api/v1/approvals/batch-approve", {
    items,
  });
}

export async function batchPayBills(
  payload: BatchPayPayload
): Promise<BatchPayResult> {
  return backendApi.post<BatchPayResult>("/api/v1/approvals/batch-pay", payload);
}
