import {
  ContractorPaymentMode,
  ProjectVendorBoard,
  VendorBill,
  VendorBillType,
  VendorContractor,
  VendorPayment,
} from "@/models/models";
import { backendApi } from "@/utils/api";

function serverHeaders(sessionToken?: string): HeadersInit | undefined {
  if (!sessionToken) return undefined;
  return {
    Authorization: `Bearer ${sessionToken}`,
    "X-Session-Token": sessionToken,
  };
}

export async function fetchSuppliers(
  sessionToken?: string
): Promise<VendorContractor[]> {
  return backendApi.get<VendorContractor[]>("/api/v1/vendors", {
    headers: serverHeaders(sessionToken),
    cache: "no-store",
  });
}

export async function createSupplier(payload: {
  name: string;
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
  credit_terms_days?: number;
  supplied_categories?: string | null;
  city?: string;
  opening_balance?: number;
  opening_balance_date?: string | null;
  opening_balance_notes?: string | null;
}): Promise<VendorContractor> {
  return backendApi.post<VendorContractor>("/api/v1/vendors", payload);
}

export async function updateSupplier(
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
    credit_terms_days?: number;
    supplied_categories?: string | null;
    opening_balance?: number;
    opening_balance_date?: string | null;
    opening_balance_notes?: string | null;
    is_active?: boolean;
  }
): Promise<VendorContractor> {
  return backendApi.patch<VendorContractor>(`/api/v1/vendors/${vendorId}`, payload);
}

export async function fetchProjectVendorBoard(
  projectId: number,
  sessionToken?: string
): Promise<ProjectVendorBoard> {
  return backendApi.get<ProjectVendorBoard>(
    `/api/v1/vendors/projects/${projectId}`,
    {
      headers: serverHeaders(sessionToken),
      cache: "no-store",
    }
  );
}

export async function createVendorBill(
  projectId: number,
  payload: {
    purchase_order_id: number;
    bill_type: VendorBillType;
    vendor_invoice_number: string;
    bill_date: string;
    due_date?: string | null;
    base_amount: number;
    gst_amount: number;
    tds_deducted: number;
    debit_note_amount: number;
    advance_adjusted: number;
    grn_allocations: { grn_id: number; billed_quantity: number }[];
    notes?: string | null;
  }
): Promise<VendorBill> {
  return backendApi.post<VendorBill>(
    `/api/v1/vendors/projects/${projectId}/bills`,
    payload
  );
}

export async function approveVendorBill(billId: number): Promise<VendorBill> {
  return backendApi.post<VendorBill>(`/api/v1/vendors/bills/${billId}/approve`);
}

export async function rejectVendorBill(billId: number): Promise<VendorBill> {
  return backendApi.post<VendorBill>(`/api/v1/vendors/bills/${billId}/reject`);
}

export async function recordVendorPayment(
  projectId: number,
  payload: {
    bill_id: number;
    payment_date: string;
    amount_paid: number;
    payment_mode: ContractorPaymentMode;
    reference_number?: string | null;
    notes?: string | null;
  }
): Promise<VendorPayment> {
  return backendApi.post<VendorPayment>(
    `/api/v1/vendors/projects/${projectId}/payments`,
    payload
  );
}
