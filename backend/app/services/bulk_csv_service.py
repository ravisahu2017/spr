import csv
import io
from fastapi import HTTPException, status
from pydantic import ValidationError
from sqlalchemy.orm import Session

from app.db.models.user import User, UserRole
from app.db.models.vendor_contractor import SUPPLIER_VENDOR_TYPES, VendorType
from app.models.bulk_csv import BulkCsvImportResponse, BulkCsvRowError
from app.models.contractor import (
    VendorContractorCreateRequest,
    VendorContractorUpdateRequest,
)
from app.models.inventory import MaterialCreateRequest, MaterialUpdateRequest
from app.models.vendor import SupplierCreateRequest, SupplierUpdateRequest
from app.services.contractor_service import ContractorService
from app.services.inventory_service import InventoryService
from app.services.rbac_service import RBACService
from app.services.vendor_service import VendorService

MAX_CSV_BYTES = 2 * 1024 * 1024
MAX_CSV_ROWS = 500

MATERIAL_CSV_HEADERS = [
    "code",
    "name",
    "category",
    "unit",
    "default_reorder_level",
    "reference_unit_price",
    "is_active",
]

SUPPLIER_CSV_HEADERS = [
    "name",
    "phone",
    "contact_person",
    "email",
    "supplied_categories",
    "credit_terms_days",
    "pan_number",
    "gst_number",
    "bank_name",
    "bank_account_number",
    "bank_ifsc",
    "agreed_rate_summary",
    "city",
    "is_active",
]

CONTRACTOR_CSV_HEADERS = [
    "name",
    "vendor_type",
    "phone",
    "contact_person",
    "email",
    "pan_number",
    "gst_number",
    "bank_name",
    "bank_account_number",
    "bank_ifsc",
    "agreed_rate_summary",
    "city",
    "is_active",
]


def _parse_bool(raw: str | None, default: bool = True) -> bool:
    if raw is None or not raw.strip():
        return default
    val = raw.strip().lower()
    if val in {"true", "yes", "1", "active", "y"}:
        return True
    if val in {"false", "no", "0", "inactive", "n"}:
        return False
    raise ValueError(f"Invalid active status '{raw}'. Use true/false or yes/no.")


def _parse_optional_float(raw: str | None, field_label: str) -> float | None:
    if raw is None or not raw.strip():
        return None
    try:
        return float(raw.strip().replace(",", ""))
    except ValueError as exc:
        raise ValueError(f"Invalid number for {field_label}: '{raw}'.") from exc


def _parse_optional_int(raw: str | None, default: int, field_label: str) -> int:
    if raw is None or not raw.strip():
        return default
    try:
        return int(float(raw.strip().replace(",", "")))
    except ValueError as exc:
        raise ValueError(f"Invalid whole number for {field_label}: '{raw}'.") from exc


def _format_error(exc: Exception) -> str:
    if isinstance(exc, HTTPException):
        return str(exc.detail)
    if isinstance(exc, ValidationError):
        parts: list[str] = []
        for err in exc.errors():
            loc = ".".join(str(x) for x in err.get("loc", []) if x != "__root__")
            msg = err.get("msg", "Invalid value").replace("Value error, ", "")
            parts.append(f"{loc}: {msg}" if loc else msg)
        return "; ".join(parts) if parts else "Validation failed."
    return str(exc)


def _decode_csv_rows(
    raw_bytes: bytes, required_columns: set[str]
) -> list[tuple[int, dict[str, str]]]:
    if not raw_bytes:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Uploaded CSV file is empty."
        )
    if len(raw_bytes) > MAX_CSV_BYTES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="CSV file exceeds maximum size limit of 2 MB.",
        )
    try:
        text = raw_bytes.decode("utf-8-sig")
    except UnicodeDecodeError:
        try:
            text = raw_bytes.decode("latin-1")
        except UnicodeDecodeError as exc:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Unable to decode CSV file. Save as UTF-8 CSV and retry.",
            ) from exc

    reader = csv.DictReader(io.StringIO(text))
    if not reader.fieldnames:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="CSV header row is missing.",
        )

    normalized_headers = {
        (h or "").strip().lower() for h in reader.fieldnames if (h or "").strip()
    }
    missing = sorted(required_columns - normalized_headers)
    if missing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Missing required CSV column(s): {', '.join(missing)}.",
        )

    rows: list[tuple[int, dict[str, str]]] = []
    for row_idx, raw_row in enumerate(reader, start=2):
        cleaned = {
            (k or "").strip().lower(): (v or "").strip()
            for k, v in raw_row.items()
            if k is not None
        }
        if not any(cleaned.values()):
            continue
        rows.append((row_idx, cleaned))
        if len(rows) > MAX_CSV_ROWS:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"CSV exceeds maximum of {MAX_CSV_ROWS} rows per upload.",
            )

    if not rows:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="CSV contains no data rows.",
        )
    return rows


def _render_csv(headers: list[str], rows: list[list[object]]) -> bytes:
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(headers)
    for row in rows:
        writer.writerow(["" if val is None else val for val in row])
    return ("\ufeff" + buf.getvalue()).encode("utf-8")


class BulkCsvService:
    """Excel-compatible CSV export and validated bulk import for Materials, Suppliers & Contractors."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.inventory = InventoryService(db)
        self.vendors = VendorService(db)
        self.contractors = ContractorService(db)

    # ── Materials (Owner-only) ─────────────────────────────────────────────

    def export_materials_csv(self, user: User, template_only: bool = False) -> bytes:
        RBACService.require_roles(user, (UserRole.OWNER,))
        if template_only:
            sample = [
                ["MAT-SAMPLE-01", "OPC 53 Grade Cement", "Cement", "bags", 100, 410, "true"]
            ]
            return _render_csv(MATERIAL_CSV_HEADERS, sample)

        materials = self.inventory.list_materials(include_inactive=True, user=user)
        rows = [
            [
                m.code,
                m.name,
                m.category,
                m.unit,
                m.default_reorder_level,
                m.reference_unit_price if m.reference_unit_price is not None else "",
                "true" if m.is_active else "false",
            ]
            for m in materials
        ]
        return _render_csv(MATERIAL_CSV_HEADERS, rows)

    def _next_auto_material_code(self, existing_codes: set[str]) -> str:
        seq = 1
        while True:
            candidate = f"MAT-IMP-{seq:03d}"
            if candidate not in existing_codes:
                existing_codes.add(candidate)
                return candidate
            seq += 1

    def import_materials_csv(
        self, raw_bytes: bytes, update_existing: bool, user: User
    ) -> BulkCsvImportResponse:
        RBACService.require_roles(user, (UserRole.OWNER,))
        rows = _decode_csv_rows(raw_bytes, {"name", "category", "unit"})

        all_materials = self.inventory.list_materials(include_inactive=True, user=user)
        by_code = {m.code.upper(): m for m in all_materials}
        by_name = {m.name.strip().lower(): m for m in all_materials}
        existing_codes = set(by_code.keys())

        result = BulkCsvImportResponse()
        for row_num, data in rows:
            name = data.get("name", "")
            raw_code = data.get("code", "").upper()
            identifier = raw_code or name or f"Row {row_num}"
            try:
                reorder = _parse_optional_float(
                    data.get("default_reorder_level"), "default_reorder_level"
                )
                ref_price = _parse_optional_float(
                    data.get("reference_unit_price"), "reference_unit_price"
                )
                is_active = _parse_bool(data.get("is_active"), default=True)

                existing = (
                    by_code.get(raw_code) if raw_code else None
                ) or (by_name.get(name.lower()) if name else None)

                if existing:
                    if not update_existing:
                        result.skipped_count += 1
                        continue
                    payload = MaterialUpdateRequest(
                        name=name or existing.name,
                        category=data.get("category") or existing.category,
                        unit=data.get("unit") or existing.unit,
                        default_reorder_level=(
                            reorder if reorder is not None else existing.default_reorder_level
                        ),
                        reference_unit_price=ref_price,
                        is_active=is_active,
                    )
                    updated = self.inventory.update_material(existing.id, payload, user)
                    by_code[updated.code.upper()] = updated
                    by_name[updated.name.strip().lower()] = updated
                    result.updated_count += 1
                else:
                    code = raw_code or self._next_auto_material_code(existing_codes)
                    payload = MaterialCreateRequest(
                        code=code,
                        name=name,
                        category=data.get("category", ""),
                        unit=data.get("unit", ""),
                        default_reorder_level=reorder if reorder is not None else 0.0,
                        reference_unit_price=ref_price,
                    )
                    created = self.inventory.create_material(payload, user)
                    if not is_active:
                        created = self.inventory.update_material(
                            created.id, MaterialUpdateRequest(is_active=False), user
                        )
                    by_code[created.code.upper()] = created
                    by_name[created.name.strip().lower()] = created
                    existing_codes.add(created.code.upper())
                    result.created_count += 1
            except Exception as exc:
                self.db.rollback()
                result.errors.append(
                    BulkCsvRowError(
                        row_number=row_num,
                        identifier=identifier,
                        reason=_format_error(exc),
                    )
                )
        return result

    # ── Material Suppliers / Vendors (Owner, Project Owner, Accounts & Sales) ──

    def _require_directory_access(self, user: User) -> None:
        RBACService.require_roles(
            user, (UserRole.OWNER, UserRole.PROJECT_OWNER, UserRole.ACCOUNTS_SALES)
        )

    def export_suppliers_csv(self, user: User, template_only: bool = False) -> bytes:
        self._require_directory_access(user)
        if template_only:
            sample = [
                [
                    "NCR Steel & Cement Depot",
                    "9810200199",
                    "Suresh Gupta",
                    "sales@ncrsteel.in",
                    "Cement, TMT Steel",
                    30,
                    "ABCDE1234F",
                    "09ABCDE1234F1Z5",
                    "HDFC Bank",
                    "50200012345678",
                    "HDFC0001245",
                    "PPC Cement ₹390/bag",
                    "Ghaziabad",
                    "true",
                ]
            ]
            return _render_csv(SUPPLIER_CSV_HEADERS, sample)

        suppliers = self.vendors.list_suppliers(user)
        rows = [
            [
                s.name,
                s.phone,
                s.contact_person or "",
                s.email or "",
                s.supplied_categories or "",
                s.credit_terms_days,
                s.pan_number or "",
                s.gst_number or "",
                s.bank_name or "",
                s.bank_account_number or "",
                s.bank_ifsc or "",
                s.agreed_rate_summary or "",
                s.city,
                "true" if s.is_active else "false",
            ]
            for s in suppliers
        ]
        return _render_csv(SUPPLIER_CSV_HEADERS, rows)

    def import_suppliers_csv(
        self, raw_bytes: bytes, update_existing: bool, user: User
    ) -> BulkCsvImportResponse:
        self._require_directory_access(user)
        rows = _decode_csv_rows(raw_bytes, {"name", "phone"})

        all_parties = self.vendors.vendors.list_vendors(active_only=False)
        by_name = {v.name.strip().lower(): v for v in all_parties}

        result = BulkCsvImportResponse()
        for row_num, data in rows:
            name = data.get("name", "")
            identifier = name or f"Row {row_num}"
            try:
                credit_days = _parse_optional_int(
                    data.get("credit_terms_days"), 30, "credit_terms_days"
                )
                is_active = _parse_bool(data.get("is_active"), default=True)
                existing = by_name.get(name.lower()) if name else None

                if existing:
                    if existing.vendor_type != VendorType.MATERIAL_SUPPLIER.value:
                        raise ValueError(
                            f"'{existing.name}' already exists as a Contractor (not a Material Supplier)."
                        )
                    if not update_existing:
                        result.skipped_count += 1
                        continue
                    payload = SupplierUpdateRequest(
                        phone=data.get("phone") or existing.phone,
                        contact_person=data.get("contact_person") or None,
                        email=data.get("email") or None,
                        supplied_categories=data.get("supplied_categories") or None,
                        credit_terms_days=credit_days,
                        pan_number=data.get("pan_number") or None,
                        gst_number=data.get("gst_number") or None,
                        bank_name=data.get("bank_name") or None,
                        bank_account_number=data.get("bank_account_number") or None,
                        bank_ifsc=data.get("bank_ifsc") or None,
                        agreed_rate_summary=data.get("agreed_rate_summary") or None,
                        is_active=is_active,
                    )
                    updated = self.vendors.update_supplier(existing.id, payload, user)
                    by_name[updated.name.strip().lower()] = updated
                    result.updated_count += 1
                else:
                    payload = SupplierCreateRequest(
                        name=name,
                        phone=data.get("phone", ""),
                        contact_person=data.get("contact_person") or None,
                        email=data.get("email") or None,
                        supplied_categories=data.get("supplied_categories") or None,
                        credit_terms_days=credit_days,
                        pan_number=data.get("pan_number") or None,
                        gst_number=data.get("gst_number") or None,
                        bank_name=data.get("bank_name") or None,
                        bank_account_number=data.get("bank_account_number") or None,
                        bank_ifsc=data.get("bank_ifsc") or None,
                        agreed_rate_summary=data.get("agreed_rate_summary") or None,
                        city=data.get("city") or "Ghaziabad",
                    )
                    created = self.vendors.create_supplier(payload, user)
                    if not is_active:
                        created = self.vendors.update_supplier(
                            created.id, SupplierUpdateRequest(is_active=False), user
                        )
                    by_name[created.name.strip().lower()] = created
                    result.created_count += 1
            except Exception as exc:
                self.db.rollback()
                result.errors.append(
                    BulkCsvRowError(
                        row_number=row_num,
                        identifier=identifier,
                        reason=_format_error(exc),
                    )
                )
        return result

    # ── Contractors (Owner, Project Owner, Accounts & Sales) ───────────────

    def export_contractors_csv(self, user: User, template_only: bool = False) -> bytes:
        self._require_directory_access(user)
        if template_only:
            sample = [
                [
                    "Sharma Civil Contractors",
                    "civil_contractor",
                    "9810200188",
                    "Ramesh Sharma",
                    "ramesh@sharmacivil.in",
                    "AAJFS4321K",
                    "09AAJFS4321K1Z8",
                    "SBI",
                    "321098441002",
                    "SBIN0004120",
                    "₹240/sqft RCC slab & brickwork",
                    "Ghaziabad",
                    "true",
                ]
            ]
            return _render_csv(CONTRACTOR_CSV_HEADERS, sample)

        contractors = self.contractors.list_vendors(user)
        rows = [
            [
                c.name,
                c.vendor_type,
                c.phone,
                c.contact_person or "",
                c.email or "",
                c.pan_number or "",
                c.gst_number or "",
                c.bank_name or "",
                c.bank_account_number or "",
                c.bank_ifsc or "",
                c.agreed_rate_summary or "",
                c.city,
                "true" if c.is_active else "false",
            ]
            for c in contractors
        ]
        return _render_csv(CONTRACTOR_CSV_HEADERS, rows)

    def import_contractors_csv(
        self, raw_bytes: bytes, update_existing: bool, user: User
    ) -> BulkCsvImportResponse:
        self._require_directory_access(user)
        rows = _decode_csv_rows(raw_bytes, {"name", "phone"})

        all_parties = self.contractors.vendors.list_vendors(active_only=False)
        by_name = {v.name.strip().lower(): v for v in all_parties}

        result = BulkCsvImportResponse()
        for row_num, data in rows:
            name = data.get("name", "")
            identifier = name or f"Row {row_num}"
            try:
                is_active = _parse_bool(data.get("is_active"), default=True)
                vendor_type = data.get("vendor_type") or VendorType.CIVIL_CONTRACTOR.value
                existing = by_name.get(name.lower()) if name else None

                if existing:
                    if existing.vendor_type in SUPPLIER_VENDOR_TYPES:
                        raise ValueError(
                            f"'{existing.name}' already exists as a Material Supplier (not a Contractor)."
                        )
                    if not update_existing:
                        result.skipped_count += 1
                        continue
                    payload = VendorContractorUpdateRequest(
                        phone=data.get("phone") or existing.phone,
                        contact_person=data.get("contact_person") or None,
                        email=data.get("email") or None,
                        pan_number=data.get("pan_number") or None,
                        gst_number=data.get("gst_number") or None,
                        bank_name=data.get("bank_name") or None,
                        bank_account_number=data.get("bank_account_number") or None,
                        bank_ifsc=data.get("bank_ifsc") or None,
                        agreed_rate_summary=data.get("agreed_rate_summary") or None,
                        is_active=is_active,
                    )
                    updated = self.contractors.update_vendor(existing.id, payload, user)
                    by_name[updated.name.strip().lower()] = updated
                    result.updated_count += 1
                else:
                    payload = VendorContractorCreateRequest(
                        name=name,
                        vendor_type=vendor_type,
                        phone=data.get("phone", ""),
                        contact_person=data.get("contact_person") or None,
                        email=data.get("email") or None,
                        pan_number=data.get("pan_number") or None,
                        gst_number=data.get("gst_number") or None,
                        bank_name=data.get("bank_name") or None,
                        bank_account_number=data.get("bank_account_number") or None,
                        bank_ifsc=data.get("bank_ifsc") or None,
                        agreed_rate_summary=data.get("agreed_rate_summary") or None,
                        city=data.get("city") or "Ghaziabad",
                    )
                    created = self.contractors.create_vendor(payload, user)
                    if not is_active:
                        created = self.contractors.update_vendor(
                            created.id,
                            VendorContractorUpdateRequest(is_active=False),
                            user,
                        )
                    by_name[created.name.strip().lower()] = created
                    result.created_count += 1
            except Exception as exc:
                self.db.rollback()
                result.errors.append(
                    BulkCsvRowError(
                        row_number=row_num,
                        identifier=identifier,
                        reason=_format_error(exc),
                    )
                )
        return result
