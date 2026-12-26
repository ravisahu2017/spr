import { BulkCsvImportResult } from "@/models/models";
import { backendApi } from "@/utils/api";

export type BulkCsvKind =
  | "materials"
  | "suppliers"
  | "contractors"
  | "vendor_bills"
  | "contractor_bills";

function resolveEndpoints(
  kind: BulkCsvKind,
  projectId?: number
): {
  exportPath: string;
  importPath: string;
  filename: string;
  templateFilename: string;
} {
  if (kind === "vendor_bills") {
    if (!projectId) {
      throw new Error("Select a project before exporting or importing supplier bills.");
    }
    return {
      exportPath: `/api/v1/vendors/projects/${projectId}/bills/export`,
      importPath: `/api/v1/vendors/projects/${projectId}/bills/import`,
      filename: `spr_supplier_bills_p${projectId}.csv`,
      templateFilename: `spr_supplier_bills_template_p${projectId}.csv`,
    };
  }
  if (kind === "contractor_bills") {
    if (!projectId) {
      throw new Error("Select a project before exporting or importing contractor bills.");
    }
    return {
      exportPath: `/api/v1/contractors/projects/${projectId}/bills/export`,
      importPath: `/api/v1/contractors/projects/${projectId}/bills/import`,
      filename: `spr_contractor_bills_p${projectId}.csv`,
      templateFilename: `spr_contractor_bills_template_p${projectId}.csv`,
    };
  }
  if (kind === "materials") {
    return {
      exportPath: "/api/v1/inventory/materials/export",
      importPath: "/api/v1/inventory/materials/import",
      filename: "spr_materials_list.csv",
      templateFilename: "spr_materials_template.csv",
    };
  }
  if (kind === "suppliers") {
    return {
      exportPath: "/api/v1/vendors/suppliers/export",
      importPath: "/api/v1/vendors/suppliers/import",
      filename: "spr_suppliers_list.csv",
      templateFilename: "spr_suppliers_template.csv",
    };
  }
  return {
    exportPath: "/api/v1/contractors/vendors/export",
    importPath: "/api/v1/contractors/vendors/import",
    filename: "spr_contractors_list.csv",
    templateFilename: "spr_contractors_template.csv",
  };
}

export async function downloadBulkCsv(
  kind: BulkCsvKind,
  templateOnly = false,
  projectId?: number,
  dateRange?: { fromDate?: string; toDate?: string }
): Promise<void> {
  const cfg = resolveEndpoints(kind, projectId);
  const params = new URLSearchParams();
  if (templateOnly) {
    params.set("template_only", "true");
  }
  if (!templateOnly && dateRange?.fromDate) {
    params.set("from_date", dateRange.fromDate);
  }
  if (!templateOnly && dateRange?.toDate) {
    params.set("to_date", dateRange.toDate);
  }
  const qs = params.toString();
  const path = qs ? `${cfg.exportPath}?${qs}` : cfg.exportPath;
  const filename = templateOnly ? cfg.templateFilename : cfg.filename;
  return backendApi.downloadFile(path, filename);
}

export async function downloadProjectLedgerSummaryCsv(
  partyKind: "vendors" | "contractors",
  projectId: number
): Promise<void> {
  const path =
    partyKind === "vendors"
      ? `/api/v1/vendors/projects/${projectId}/ledger/export`
      : `/api/v1/contractors/projects/${projectId}/ledger/export`;
  const filename =
    partyKind === "vendors"
      ? `spr_supplier_balances_p${projectId}.csv`
      : `spr_contractor_balances_p${projectId}.csv`;
  return backendApi.downloadFile(path, filename);
}

export async function downloadPartyLedgerCsv(
  partyKind: "vendors" | "contractors",
  vendorId: number,
  vendorName: string,
  options?: { projectId?: number; fromDate?: string; toDate?: string }
): Promise<void> {
  const basePath =
    partyKind === "vendors"
      ? `/api/v1/vendors/${vendorId}/ledger/export`
      : `/api/v1/contractors/vendors/${vendorId}/ledger/export`;
  const params = new URLSearchParams();
  if (options?.projectId) params.set("project_id", String(options.projectId));
  if (options?.fromDate) params.set("from_date", options.fromDate);
  if (options?.toDate) params.set("to_date", options.toDate);
  const qs = params.toString();
  const safeSlug =
    vendorName
      .trim()
      .toLowerCase()
      .replace(/[^a-z0-9]+/g, "_")
      .replace(/^_+|_+$/g, "") || `party_${vendorId}`;
  return backendApi.downloadFile(
    qs ? `${basePath}?${qs}` : basePath,
    `spr_ledger_${safeSlug}.csv`
  );
}

export async function uploadBulkCsv(
  kind: BulkCsvKind,
  file: File,
  updateExisting: boolean,
  projectId?: number
): Promise<BulkCsvImportResult> {
  const cfg = resolveEndpoints(kind, projectId);
  const formData = new FormData();
  formData.append("file", file);
  if (kind !== "vendor_bills" && kind !== "contractor_bills") {
    formData.append("update_existing", updateExisting ? "true" : "false");
  }
  return backendApi.post<BulkCsvImportResult>(cfg.importPath, formData);
}
