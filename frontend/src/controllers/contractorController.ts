import {
  ContractorBill,
  ContractorBillType,
  ContractorPayment,
  ContractorPaymentMode,
  ContractorWorkOrder,
  ProjectContractorBoard,
  VendorContractor,
  VendorType,
} from "@/models/models";
import { backendApi } from "@/utils/api";

function serverHeaders(sessionToken?: string): HeadersInit | undefined {
  if (!sessionToken) return undefined;
  return {
    Authorization: `Bearer ${sessionToken}`,
    "X-Session-Token": sessionToken,
  };
}

export async function fetchVendors(
  sessionToken?: string
): Promise<VendorContractor[]> {
  return backendApi.get<VendorContractor[]>("/api/v1/contractors/vendors", {
    headers: serverHeaders(sessionToken),
    cache: "no-store",
  });
}

export async function createVendor(payload: {
  name: string;
  vendor_type: VendorType;
  contact_person?: string | null;
  phone: string;
  email?: string | null;
  pan_number?: string | null;
  gst_number?: string | null;
  bank_account_name?: string | null;
  bank_account_number?: string | null;
  bank_ifsc?: string | null;
  bank_name?: string | null;
  agreed_rate_summary?: string | null;
  city?: string;
  opening_balance?: number;
  opening_balance_date?: string | null;
  opening_balance_notes?: string | null;
}): Promise<VendorContractor> {
  return backendApi.post<VendorContractor>("/api/v1/contractors/vendors", payload);
}

export async function updateVendor(
  vendorId: number,
  payload: {
    contact_person?: string | null;
    phone?: string | null;
    email?: string | null;
    pan_number?: string | null;
    gst_number?: string | null;
    bank_account_name?: string | null;
    bank_account_number?: string | null;
    bank_ifsc?: string | null;
    bank_name?: string | null;
    agreed_rate_summary?: string | null;
    opening_balance?: number;
    opening_balance_date?: string | null;
    opening_balance_notes?: string | null;
    is_active?: boolean;
  }
): Promise<VendorContractor> {
  return backendApi.patch<VendorContractor>(
    `/api/v1/contractors/vendors/${vendorId}`,
    payload
  );
}

export async function fetchProjectContractorBoard(
  projectId: number,
  sessionToken?: string
): Promise<ProjectContractorBoard> {
  return backendApi.get<ProjectContractorBoard>(
    `/api/v1/contractors/projects/${projectId}`,
    {
      headers: serverHeaders(sessionToken),
      cache: "no-store",
    }
  );
}

export async function createWorkOrder(
  projectId: number,
  payload: {
    vendor_id: number;
    scope_description: string;
    contract_amount: number;
    retention_percentage: number;
    notes?: string | null;
  }
): Promise<ContractorWorkOrder> {
  return backendApi.post<ContractorWorkOrder>(
    `/api/v1/contractors/projects/${projectId}/work-orders`,
    payload
  );
}

export async function createContractorBill(
  projectId: number,
  payload: {
    work_order_id: number;
    linked_milestone_id?: number | null;
    bill_type: ContractorBillType;
    bill_date: string;
    gross_amount: number;
    advance_adjusted: number;
    notes?: string | null;
  }
): Promise<ContractorBill> {
  return backendApi.post<ContractorBill>(
    `/api/v1/contractors/projects/${projectId}/bills`,
    payload
  );
}

export async function approveContractorBill(
  billId: number
): Promise<ContractorBill> {
  return backendApi.post<ContractorBill>(
    `/api/v1/contractors/bills/${billId}/approve`
  );
}

export async function rejectContractorBill(
  billId: number
): Promise<ContractorBill> {
  return backendApi.post<ContractorBill>(
    `/api/v1/contractors/bills/${billId}/reject`
  );
}

export async function recordContractorPayment(
  projectId: number,
  payload: {
    bill_id: number;
    payment_date: string;
    amount_paid: number;
    payment_mode: ContractorPaymentMode;
    reference_number?: string | null;
    notes?: string | null;
  }
): Promise<ContractorPayment> {
  return backendApi.post<ContractorPayment>(
    `/api/v1/contractors/projects/${projectId}/payments`,
    payload
  );
}
