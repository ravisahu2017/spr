import { BulkCsvImportResult } from "@/models/models";
import { backendApi } from "@/utils/api";

export type BulkCsvKind = "materials" | "suppliers" | "contractors";

const ENDPOINTS: Record<
  BulkCsvKind,
  { exportPath: string; importPath: string; filename: string; templateFilename: string }
> = {
  materials: {
    exportPath: "/api/v1/inventory/materials/export",
    importPath: "/api/v1/inventory/materials/import",
    filename: "spr_materials_list.csv",
    templateFilename: "spr_materials_template.csv",
  },
  suppliers: {
    exportPath: "/api/v1/vendors/suppliers/export",
    importPath: "/api/v1/vendors/suppliers/import",
    filename: "spr_suppliers_list.csv",
    templateFilename: "spr_suppliers_template.csv",
  },
  contractors: {
    exportPath: "/api/v1/contractors/vendors/export",
    importPath: "/api/v1/contractors/vendors/import",
    filename: "spr_contractors_list.csv",
    templateFilename: "spr_contractors_template.csv",
  },
};

export async function downloadBulkCsv(
  kind: BulkCsvKind,
  templateOnly = false
): Promise<void> {
  const cfg = ENDPOINTS[kind];
  const path = templateOnly
    ? `${cfg.exportPath}?template_only=true`
    : cfg.exportPath;
  const filename = templateOnly ? cfg.templateFilename : cfg.filename;
  return backendApi.downloadFile(path, filename);
}

export async function uploadBulkCsv(
  kind: BulkCsvKind,
  file: File,
  updateExisting: boolean
): Promise<BulkCsvImportResult> {
  const cfg = ENDPOINTS[kind];
  const formData = new FormData();
  formData.append("file", file);
  formData.append("update_existing", updateExisting ? "true" : "false");
  return backendApi.post<BulkCsvImportResult>(cfg.importPath, formData);
}
