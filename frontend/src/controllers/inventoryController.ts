import {
  GoodsReceiptNoteItem,
  GRNVerificationStatus,
  MaterialConsumptionItem,
  MaterialItem,
  ProjectInventoryBoard,
  PurchaseOrderItem,
} from "@/models/models";
import { backendApi } from "@/utils/api";

function serverHeaders(sessionToken?: string): HeadersInit | undefined {
  if (!sessionToken) return undefined;
  return {
    Authorization: `Bearer ${sessionToken}`,
    "X-Session-Token": sessionToken,
  };
}

export async function fetchMaterials(
  sessionToken?: string
): Promise<MaterialItem[]> {
  return backendApi.get<MaterialItem[]>("/api/v1/inventory/materials", {
    headers: serverHeaders(sessionToken),
    cache: "no-store",
  });
}

export async function fetchProjectInventoryBoard(
  projectId: number,
  sessionToken?: string
): Promise<ProjectInventoryBoard> {
  return backendApi.get<ProjectInventoryBoard>(
    `/api/v1/inventory/projects/${projectId}`,
    {
      headers: serverHeaders(sessionToken),
      cache: "no-store",
    }
  );
}

export async function upsertBoqBudget(
  projectId: number,
  payload: {
    material_id: number;
    estimated_quantity: number;
    estimated_unit_rate: number;
    low_stock_threshold: number;
    notes?: string | null;
  }
): Promise<void> {
  await backendApi.put(`/api/v1/inventory/projects/${projectId}/boq`, payload);
}

export async function createPurchaseOrder(
  projectId: number,
  payload: {
    material_id: number;
    vendor_name: string;
    ordered_quantity: number;
    unit_rate: number;
    expected_delivery_date?: string | null;
    notes?: string | null;
  }
): Promise<PurchaseOrderItem> {
  return backendApi.post<PurchaseOrderItem>(
    `/api/v1/inventory/projects/${projectId}/pos`,
    payload
  );
}

export async function recordGateGrn(
  projectId: number,
  payload: {
    material_id: number;
    received_quantity: number;
    challan_number: string;
    vehicle_number?: string;
    purchase_order_id?: number | null;
    notes?: string;
    file: File;
  }
): Promise<GoodsReceiptNoteItem> {
  const formData = new FormData();
  formData.append("material_id", String(payload.material_id));
  formData.append("received_quantity", String(payload.received_quantity));
  formData.append("challan_number", payload.challan_number);
  if (payload.vehicle_number) {
    formData.append("vehicle_number", payload.vehicle_number);
  }
  if (payload.purchase_order_id) {
    formData.append("purchase_order_id", String(payload.purchase_order_id));
  }
  if (payload.notes) {
    formData.append("notes", payload.notes);
  }
  formData.append("file", payload.file);

  return backendApi.post<GoodsReceiptNoteItem>(
    `/api/v1/inventory/projects/${projectId}/grns`,
    formData
  );
}

export async function verifyGrn(
  grnId: number,
  verification_status: GRNVerificationStatus,
  notes?: string
): Promise<GoodsReceiptNoteItem> {
  return backendApi.post<GoodsReceiptNoteItem>(
    `/api/v1/inventory/grns/${grnId}/verify`,
    { verification_status, notes }
  );
}

export async function logMaterialConsumption(
  projectId: number,
  payload: {
    material_id: number;
    floor_id?: number | null;
    consumption_date: string;
    quantity_consumed: number;
    purpose_notes?: string | null;
  }
): Promise<MaterialConsumptionItem> {
  return backendApi.post<MaterialConsumptionItem>(
    `/api/v1/inventory/projects/${projectId}/consumptions`,
    payload
  );
}
