import { MasterCategory } from "@/models/models";

export type MasterTabId = "materials" | "stages" | MasterCategory;

export const MASTER_TAB_IDS: ReadonlyArray<MasterTabId> = [
  "materials",
  "stages",
  "contractor_trade",
  "unit_type",
  "unit_facing",
  "payment_mode",
  "hold_duration",
  "gst_slab",
  "material_category",
  "material_unit",
];

/** Validate that a URL `?tab=` query param maps to a known Settings tab. */
export function isValidMasterTab(
  value: string | undefined | null
): value is MasterTabId {
  return Boolean(
    value && (MASTER_TAB_IDS as ReadonlyArray<string>).includes(value)
  );
}
