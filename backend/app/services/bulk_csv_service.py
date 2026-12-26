import csv
from datetime import date
import io
from fastapi import HTTPException, status
from pydantic import ValidationError
from sqlalchemy.orm import Session

from app.db.models.contractor_bill import ContractorBill, ContractorBillStatus, ContractorBillType
from app.db.models.contractor_payment import ContractorPayment
from app.db.models.project import Project
from app.db.models.user import User, UserRole
from app.db.models.vendor_bill import VendorBill, VendorBillStatus, VendorBillType
from app.db.models.vendor_contractor import SUPPLIER_VENDOR_TYPES, VendorType
from app.db.models.vendor_payment import VendorPayment
from app.models.bulk_csv import BulkCsvImportResponse, BulkCsvRowError
from app.models.contractor import (
    ContractorBillCreateRequest,
    VendorContractorCreateRequest,
    VendorContractorUpdateRequest,
)
from app.models.inventory import MaterialCreateRequest, MaterialUpdateRequest
from app.models.vendor import (
    SupplierCreateRequest,
    SupplierUpdateRequest,
    VendorBillCreateRequest,
    VendorBillGrnAllocationRequest,
)
from app.services.contractor_service import ContractorService
from app.services.inventory_service import InventoryService
from app.services.project_service import ProjectService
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
    "opening_balance",
    "opening_balance_date",
    "opening_balance_notes",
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
    "opening_balance",
    "opening_balance_date",
    "opening_balance_notes",
    "is_active",
]

PARTY_LEDGER_CSV_HEADERS = [
    "Date",
    "Entry Type",
    "Project",
    "Reference #",
    "Description",
    "Payment Mode",
    "Debit (Billed ₹)",
    "Credit (Paid ₹)",
    "Running Balance (₹)",
    "Status / Notes",
]

VENDOR_SUMMARY_LEDGER_HEADERS = [
    "Supplier Name",
    "Categories",
    "Credit Terms (Days)",
    "Opening Balance (₹)",
    "Opening Date",
    "Total PO Value (₹)",
    "Verified GRN Value (₹)",
    "Total Invoiced (₹)",
    "Total Paid (₹)",
    "Outstanding Payable (₹)",
    "Pending Approval (₹)",
    "Overdue Amount (₹)",
]

CONTRACTOR_SUMMARY_LEDGER_HEADERS = [
    "Contractor Name",
    "Work Type",
    "Opening Balance (₹)",
    "Opening Date",
    "Contract Value (₹)",
    "Gross Billed (₹)",
    "Advances Paid (₹)",
    "Retention Held (₹)",
    "Total Paid (₹)",
    "Net Payable (₹)",
    "Pending Approval (₹)",
]

VENDOR_BILL_CSV_HEADERS = [
    "bill_number",
    "po_number",
    "vendor_name",
    "material_name",
    "bill_type",
    "vendor_invoice_number",
    "bill_date",
    "due_date",
    "grn_allocations",
    "invoiced_quantity",
    "base_amount",
    "gst_amount",
    "tds_deducted",
    "debit_note_amount",
    "advance_adjusted",
    "net_payable",
    "amount_paid",
    "balance_remaining",
    "status",
    "notes",
]

CONTRACTOR_BILL_CSV_HEADERS = [
    "bill_number",
    "work_order_number",
    "contractor_name",
    "bill_type",
    "bill_date",
    "linked_milestone_id",
    "milestone_label",
    "gross_amount",
    "retention_held",
    "advance_adjusted",
    "net_payable",
    "amount_paid",
    "balance_remaining",
    "status",
    "notes",
]


def _parse_date(raw: str | None, field_label: str) -> date:
    if raw is None or not raw.strip():
        raise ValueError(f"{field_label} is required (use YYYY-MM-DD).")
    try:
        return date.fromisoformat(raw.strip())
    except ValueError as exc:
        raise ValueError(
            f"Invalid date for {field_label}: '{raw}'. Use YYYY-MM-DD format."
        ) from exc


def _parse_optional_date(raw: str | None, field_label: str) -> date | None:
    if raw is None or not raw.strip():
        return None
    return _parse_date(raw, field_label)


def _parse_grn_allocations(
    raw: str | None, grn_by_number: dict[str, int]
) -> list[VendorBillGrnAllocationRequest]:
    if raw is None or not raw.strip():
        return []
    allocations: list[VendorBillGrnAllocationRequest] = []
    for part in raw.split(";"):
        token = part.strip()
        if not token:
            continue
        if ":" not in token:
            raise ValueError(
                f"Invalid grn_allocations item '{token}'. Use 'GRN-NUMBER:QTY' (separated by ';')."
            )
        grn_num_raw, qty_raw = token.split(":", 1)
        grn_key = grn_num_raw.strip().upper()
        grn_id = grn_by_number.get(grn_key)
        if grn_id is None:
            raise ValueError(f"GRN '{grn_num_raw.strip()}' not found in this project.")
        qty = _parse_optional_float(qty_raw, f"GRN {grn_key} qty")
        if qty is None or qty <= 0:
            raise ValueError(f"GRN '{grn_key}' billed quantity must be > 0.")
        allocations.append(
            VendorBillGrnAllocationRequest(grn_id=grn_id, billed_quantity=qty)
        )
    return allocations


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
                    0,
                    "",
                    "",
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
                round(float(s.opening_balance or 0.0), 2),
                s.opening_balance_date.isoformat() if s.opening_balance_date else "",
                s.opening_balance_notes or "",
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
                opening_bal = _parse_optional_float(
                    data.get("opening_balance"), "opening_balance"
                )
                opening_date = _parse_optional_date(
                    data.get("opening_balance_date"), "opening_balance_date"
                )
                opening_notes = data.get("opening_balance_notes") or None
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
                        opening_balance=opening_bal,
                        opening_balance_date=opening_date,
                        opening_balance_notes=opening_notes,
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
                        opening_balance=opening_bal if opening_bal is not None else 0.0,
                        opening_balance_date=opening_date,
                        opening_balance_notes=opening_notes,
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
                    0,
                    "",
                    "",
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
                round(float(c.opening_balance or 0.0), 2),
                c.opening_balance_date.isoformat() if c.opening_balance_date else "",
                c.opening_balance_notes or "",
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
                opening_bal = _parse_optional_float(
                    data.get("opening_balance"), "opening_balance"
                )
                opening_date = _parse_optional_date(
                    data.get("opening_balance_date"), "opening_balance_date"
                )
                opening_notes = data.get("opening_balance_notes") or None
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
                        opening_balance=opening_bal,
                        opening_balance_date=opening_date,
                        opening_balance_notes=opening_notes,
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
                        opening_balance=opening_bal if opening_bal is not None else 0.0,
                        opening_balance_date=opening_date,
                        opening_balance_notes=opening_notes,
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

    # ── Material Supplier Bills (Project-scoped: Owner, Project Owner, Accounts) ──

    def export_vendor_bills_csv(
        self,
        project_id: int,
        user: User,
        template_only: bool = False,
        from_date: date | None = None,
        to_date: date | None = None,
    ) -> bytes:
        if from_date and to_date and from_date > to_date:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="From date cannot be after To date.",
            )
        board = self.vendors.get_project_vendor_board(project_id, user)
        if template_only:
            sample_po = board.purchase_orders[0].po_number if board.purchase_orders else "PO-SPR-PROJ-0001"
            sample_grn = (
                f"{board.eligible_grns[0].grn_number}:{board.eligible_grns[0].remaining_billable_quantity}"
                if board.eligible_grns
                else "GRN-SPR-PROJ-0001:50"
            )
            today_str = date.today().isoformat()
            sample = [
                [
                    "",
                    sample_po,
                    "",
                    "",
                    VendorBillType.INVOICE.value,
                    "INV-2026-001",
                    today_str,
                    "",
                    sample_grn,
                    "",
                    50000,
                    9000,
                    0,
                    0,
                    0,
                    "",
                    "",
                    "",
                    "",
                    "Sample supplier invoice (leave bill_number blank for new rows)",
                ]
            ]
            return _render_csv(VENDOR_BILL_CSV_HEADERS, sample)

        rows: list[list[object]] = []
        for b in board.bills:
            if from_date and b.bill_date < from_date:
                continue
            if to_date and b.bill_date > to_date:
                continue
            grn_str = ";".join(
                f"{g.grn_number}:{g.billed_quantity}" for g in (b.grn_links or [])
            )
            rows.append(
                [
                    b.bill_number,
                    b.po_number,
                    b.vendor_name,
                    b.material_name,
                    b.bill_type.value if hasattr(b.bill_type, "value") else str(b.bill_type),
                    b.vendor_invoice_number,
                    b.bill_date.isoformat(),
                    b.due_date.isoformat(),
                    grn_str,
                    b.invoiced_quantity,
                    b.base_amount,
                    b.gst_amount,
                    b.tds_deducted,
                    b.debit_note_amount,
                    b.advance_adjusted,
                    b.net_payable,
                    b.amount_paid,
                    b.balance_remaining,
                    b.status.value if hasattr(b.status, "value") else str(b.status),
                    b.notes or "",
                ]
            )
        return _render_csv(VENDOR_BILL_CSV_HEADERS, rows)

    def import_vendor_bills_csv(
        self, project_id: int, raw_bytes: bytes, user: User
    ) -> BulkCsvImportResponse:
        board = self.vendors.get_project_vendor_board(project_id, user)
        rows = _decode_csv_rows(
            raw_bytes,
            {"po_number", "vendor_invoice_number", "bill_date", "base_amount"},
        )

        po_by_number = {
            po.po_number.strip().upper(): po for po in board.purchase_orders
        }
        project_grns = self.vendors.grns.list_for_project(project_id)
        grn_by_number = {g.grn_number.strip().upper(): g.id for g in project_grns}

        existing_bill_numbers = {b.bill_number.strip().upper() for b in board.bills}
        existing_invoice_keys = {
            (b.po_number.strip().upper(), b.vendor_invoice_number.strip().lower())
            for b in board.bills
            if (b.status.value if hasattr(b.status, "value") else str(b.status))
            != VendorBillStatus.REJECTED.value
        }

        result = BulkCsvImportResponse()
        for row_num, data in rows:
            raw_bill_no = data.get("bill_number", "").strip().upper()
            po_num = data.get("po_number", "").strip().upper()
            inv_no = data.get("vendor_invoice_number", "").strip()
            identifier = inv_no or po_num or f"Row {row_num}"
            try:
                if raw_bill_no and raw_bill_no in existing_bill_numbers:
                    result.skipped_count += 1
                    continue
                if po_num and inv_no and (po_num, inv_no.lower()) in existing_invoice_keys:
                    result.skipped_count += 1
                    continue

                po = po_by_number.get(po_num)
                if not po:
                    raise ValueError(
                        f"Purchase Order '{data.get('po_number', '')}' not found in this project."
                    )

                raw_type = (data.get("bill_type") or VendorBillType.INVOICE.value).strip().lower()
                try:
                    bill_type = VendorBillType(raw_type)
                except ValueError as exc:
                    raise ValueError(
                        f"Invalid bill_type '{raw_type}'. Use 'invoice' or 'advance'."
                    ) from exc

                bill_date = _parse_date(data.get("bill_date"), "bill_date")
                due_date = _parse_optional_date(data.get("due_date"), "due_date")
                base_amount = _parse_optional_float(data.get("base_amount"), "base_amount")
                if base_amount is None or base_amount <= 0:
                    raise ValueError("base_amount must be > 0.")

                gst_amount = _parse_optional_float(data.get("gst_amount"), "gst_amount") or 0.0
                tds_deducted = _parse_optional_float(data.get("tds_deducted"), "tds_deducted") or 0.0
                debit_note_amount = (
                    _parse_optional_float(data.get("debit_note_amount"), "debit_note_amount") or 0.0
                )
                advance_adjusted = (
                    _parse_optional_float(data.get("advance_adjusted"), "advance_adjusted") or 0.0
                )

                allocations = (
                    _parse_grn_allocations(data.get("grn_allocations"), grn_by_number)
                    if bill_type == VendorBillType.INVOICE
                    else []
                )

                payload = VendorBillCreateRequest(
                    purchase_order_id=po.id,
                    bill_type=bill_type,
                    vendor_invoice_number=inv_no,
                    bill_date=bill_date,
                    due_date=due_date,
                    base_amount=base_amount,
                    gst_amount=gst_amount,
                    tds_deducted=tds_deducted,
                    debit_note_amount=debit_note_amount,
                    advance_adjusted=advance_adjusted,
                    grn_allocations=allocations,
                    notes=data.get("notes") or None,
                )
                created = self.vendors.create_bill(project_id, payload, user)
                existing_bill_numbers.add(created.bill_number.strip().upper())
                existing_invoice_keys.add((po_num, inv_no.lower()))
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

    # ── Contractor Bills (Project-scoped: Owner, Project Owner, Accounts) ──

    def export_contractor_bills_csv(
        self,
        project_id: int,
        user: User,
        template_only: bool = False,
        from_date: date | None = None,
        to_date: date | None = None,
    ) -> bytes:
        if from_date and to_date and from_date > to_date:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="From date cannot be after To date.",
            )
        board = self.contractors.get_project_contractor_board(project_id, user)
        if template_only:
            sample_wo = (
                board.work_orders[0].work_order_number
                if board.work_orders
                else "WO-SPR-PROJ-0001"
            )
            today_str = date.today().isoformat()
            sample = [
                [
                    "",
                    sample_wo,
                    "",
                    ContractorBillType.MILESTONE_TRANCHE.value,
                    today_str,
                    "",
                    "",
                    100000,
                    "",
                    0,
                    "",
                    "",
                    "",
                    "",
                    "Sample contractor bill (leave bill_number blank for new rows)",
                ]
            ]
            return _render_csv(CONTRACTOR_BILL_CSV_HEADERS, sample)

        rows: list[list[object]] = []
        for b in board.bills:
            if from_date and b.bill_date < from_date:
                continue
            if to_date and b.bill_date > to_date:
                continue
            rows.append(
                [
                    b.bill_number,
                    b.work_order_number,
                    b.vendor_name,
                    b.bill_type.value if hasattr(b.bill_type, "value") else str(b.bill_type),
                    b.bill_date.isoformat(),
                    b.linked_milestone_id if b.linked_milestone_id is not None else "",
                    b.milestone_label or "",
                    b.gross_amount,
                    b.retention_held,
                    b.advance_adjusted,
                    b.net_payable,
                    b.amount_paid,
                    b.balance_remaining,
                    b.status.value if hasattr(b.status, "value") else str(b.status),
                    b.notes or "",
                ]
            )
        return _render_csv(CONTRACTOR_BILL_CSV_HEADERS, rows)

    def import_contractor_bills_csv(
        self, project_id: int, raw_bytes: bytes, user: User
    ) -> BulkCsvImportResponse:
        board = self.contractors.get_project_contractor_board(project_id, user)
        rows = _decode_csv_rows(
            raw_bytes, {"work_order_number", "bill_date", "gross_amount"}
        )

        wo_by_number = {
            wo.work_order_number.strip().upper(): wo for wo in board.work_orders
        }
        existing_bill_numbers = {b.bill_number.strip().upper() for b in board.bills}

        result = BulkCsvImportResponse()
        for row_num, data in rows:
            raw_bill_no = data.get("bill_number", "").strip().upper()
            wo_num = data.get("work_order_number", "").strip().upper()
            identifier = raw_bill_no or wo_num or f"Row {row_num}"
            try:
                if raw_bill_no and raw_bill_no in existing_bill_numbers:
                    result.skipped_count += 1
                    continue

                wo = wo_by_number.get(wo_num)
                if not wo:
                    raise ValueError(
                        f"Work Order '{data.get('work_order_number', '')}' not found in this project."
                    )

                raw_type = (
                    data.get("bill_type") or ContractorBillType.MILESTONE_TRANCHE.value
                ).strip().lower()
                try:
                    bill_type = ContractorBillType(raw_type)
                except ValueError as exc:
                    raise ValueError(
                        f"Invalid bill_type '{raw_type}'. Use 'milestone_tranche', 'advance', or 'retention_release'."
                    ) from exc

                bill_date = _parse_date(data.get("bill_date"), "bill_date")
                gross_amount = _parse_optional_float(data.get("gross_amount"), "gross_amount")
                if gross_amount is None or gross_amount <= 0:
                    raise ValueError("gross_amount must be > 0.")

                retention_held = _parse_optional_float(
                    data.get("retention_held"), "retention_held"
                )
                advance_adjusted = (
                    _parse_optional_float(data.get("advance_adjusted"), "advance_adjusted") or 0.0
                )
                raw_ms = data.get("linked_milestone_id", "").strip()
                linked_milestone_id = (
                    _parse_optional_int(raw_ms, 0, "linked_milestone_id") if raw_ms else None
                )

                payload = ContractorBillCreateRequest(
                    work_order_id=wo.id,
                    linked_milestone_id=linked_milestone_id,
                    bill_type=bill_type,
                    bill_date=bill_date,
                    gross_amount=gross_amount,
                    retention_held=retention_held,
                    advance_adjusted=advance_adjusted,
                    notes=data.get("notes") or None,
                )
                created = self.contractors.create_bill(project_id, payload, user)
                existing_bill_numbers.add(created.bill_number.strip().upper())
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

    # ── Chronological Party Ledger & Project Summary Ledger CSV Exports ─────

    def export_project_vendor_ledger_summary_csv(
        self, project_id: int, user: User
    ) -> bytes:
        board = self.vendors.get_project_vendor_board(project_id, user)
        rows = [
            [
                row.vendor_name,
                row.supplied_categories or "",
                row.credit_terms_days,
                round(row.opening_balance, 2),
                row.opening_balance_date.isoformat() if row.opening_balance_date else "",
                round(row.total_po_value, 2),
                round(row.verified_grn_value, 2),
                round(row.total_invoiced, 2),
                round(row.total_paid, 2),
                round(row.outstanding_payable, 2),
                round(row.pending_approval_amount, 2),
                round(row.overdue_amount, 2),
            ]
            for row in board.vendor_ledger
        ]
        return _render_csv(VENDOR_SUMMARY_LEDGER_HEADERS, rows)

    def export_project_contractor_ledger_summary_csv(
        self, project_id: int, user: User
    ) -> bytes:
        board = self.contractors.get_project_contractor_board(project_id, user)
        rows = [
            [
                row.vendor_name,
                row.vendor_type,
                round(row.opening_balance, 2),
                row.opening_balance_date.isoformat() if row.opening_balance_date else "",
                round(row.total_contract_value, 2),
                round(row.total_gross_billed, 2),
                round(row.advances_paid, 2),
                round(row.retention_held_balance, 2),
                round(row.total_paid, 2),
                round(row.net_balance_payable, 2),
                round(row.pending_approval_amount, 2),
            ]
            for row in board.vendor_ledger
        ]
        return _render_csv(CONTRACTOR_SUMMARY_LEDGER_HEADERS, rows)

    def export_party_ledger_csv(
        self,
        vendor_id: int,
        is_supplier: bool,
        user: User,
        project_id: int | None = None,
        from_date: date | None = None,
        to_date: date | None = None,
    ) -> tuple[bytes, str]:
        self._require_directory_access(user)
        if from_date and to_date and from_date > to_date:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="From date cannot be after To date.",
            )
        if project_id is not None:
            ProjectService._ensure_project_access(user, project_id)

        vendor = self.vendors.vendors.get(vendor_id)
        if not vendor:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Supplier not found." if is_supplier else "Contractor not found.",
            )
        if is_supplier and vendor.vendor_type != VendorType.MATERIAL_SUPPLIER.value:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Supplier not found."
            )
        if not is_supplier and vendor.vendor_type in SUPPLIER_VENDOR_TYPES:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Contractor not found."
            )

        allowed_project_ids: set[int] | None = None
        if project_id is not None:
            allowed_project_ids = {project_id}
        elif UserRole(user.role) == UserRole.PROJECT_OWNER:
            allowed_project_ids = set(user.assigned_project_ids or [])

        projects_map = {
            p.id: p.code for p in self.db.query(Project).all()
        }

        events: list[tuple[date, int, int, str, str, str, str, str, float, float, str]] = []
        if is_supplier:
            bill_q = self.db.query(VendorBill).filter(
                VendorBill.vendor_id == vendor_id,
                VendorBill.status != VendorBillStatus.REJECTED.value,
            )
            pay_q = self.db.query(VendorPayment).filter(
                VendorPayment.vendor_id == vendor_id
            )
            if allowed_project_ids is not None:
                if not allowed_project_ids:
                    bills_list, pays_list = [], []
                else:
                    bills_list = bill_q.filter(VendorBill.project_id.in_(allowed_project_ids)).all()
                    pays_list = pay_q.filter(VendorPayment.project_id.in_(allowed_project_ids)).all()
            else:
                bills_list = bill_q.all()
                pays_list = pay_q.all()

            for b in bills_list:
                events.append(
                    (
                        b.bill_date,
                        0,
                        b.id,
                        "Supplier Advance" if b.bill_type == VendorBillType.ADVANCE.value else "Supplier Bill",
                        projects_map.get(b.project_id, f"P-{b.project_id}"),
                        b.bill_number,
                        f"Inv #{b.vendor_invoice_number}",
                        "",
                        round(float(b.net_payable), 2),
                        0.0,
                        f"{b.status}{(' · ' + b.notes) if b.notes else ''}",
                    )
                )
            for p in pays_list:
                events.append(
                    (
                        p.payment_date,
                        1,
                        p.id,
                        "Payment",
                        projects_map.get(p.project_id, f"P-{p.project_id}"),
                        p.payment_number,
                        f"Ref: {p.reference_number}" if p.reference_number else "Disbursement",
                        p.payment_mode,
                        0.0,
                        round(float(p.amount_paid), 2),
                        p.notes or "",
                    )
                )
        else:
            bill_q = self.db.query(ContractorBill).filter(
                ContractorBill.vendor_id == vendor_id,
                ContractorBill.status != ContractorBillStatus.REJECTED.value,
            )
            pay_q = self.db.query(ContractorPayment).filter(
                ContractorPayment.vendor_id == vendor_id
            )
            if allowed_project_ids is not None:
                if not allowed_project_ids:
                    bills_list, pays_list = [], []
                else:
                    bills_list = bill_q.filter(ContractorBill.project_id.in_(allowed_project_ids)).all()
                    pays_list = pay_q.filter(ContractorPayment.project_id.in_(allowed_project_ids)).all()
            else:
                bills_list = bill_q.all()
                pays_list = pay_q.all()

            for b in bills_list:
                events.append(
                    (
                        b.bill_date,
                        0,
                        b.id,
                        f"Contractor {b.bill_type.replace('_', ' ').title()}",
                        projects_map.get(b.project_id, f"P-{b.project_id}"),
                        b.bill_number,
                        f"Gross ₹{b.gross_amount:,.0f}" + (f" · Ret ₹{b.retention_held:,.0f}" if b.retention_held else ""),
                        "",
                        round(float(b.net_payable), 2),
                        0.0,
                        f"{b.status}{(' · ' + b.notes) if b.notes else ''}",
                    )
                )
            for p in pays_list:
                events.append(
                    (
                        p.payment_date,
                        1,
                        p.id,
                        "Payment",
                        projects_map.get(p.project_id, f"P-{p.project_id}"),
                        p.payment_number,
                        f"Ref: {p.reference_number}" if p.reference_number else "Disbursement",
                        p.payment_mode,
                        0.0,
                        round(float(p.amount_paid), 2),
                        p.notes or "",
                    )
                )

        events.sort(key=lambda e: (e[0], e[1], e[2]))

        opening_bal = round(float(vendor.opening_balance or 0.0), 2)
        running_bal = opening_bal
        rows: list[list[object]] = []

        # Roll any pre-from_date events into brought-forward balance
        if from_date:
            for ev in events:
                if ev[0] < from_date:
                    running_bal = round(running_bal + ev[8] - ev[9], 2)
            rows.append(
                [
                    from_date.isoformat(),
                    "Opening / Brought Forward",
                    "All" if project_id is None else projects_map.get(project_id, ""),
                    "",
                    vendor.name,
                    "",
                    round(running_bal, 2) if running_bal > 0 else 0.0,
                    round(abs(running_bal), 2) if running_bal < 0 else 0.0,
                    round(running_bal, 2),
                    vendor.opening_balance_notes or "Brought forward balance",
                ]
            )
        else:
            rows.append(
                [
                    vendor.opening_balance_date.isoformat() if vendor.opening_balance_date else "",
                    "Opening Balance",
                    "All" if project_id is None else projects_map.get(project_id, ""),
                    "",
                    vendor.name,
                    "",
                    round(opening_bal, 2) if opening_bal > 0 else 0.0,
                    round(abs(opening_bal), 2) if opening_bal < 0 else 0.0,
                    round(opening_bal, 2),
                    vendor.opening_balance_notes or "",
                ]
            )

        total_debit = round(running_bal, 2) if running_bal > 0 else 0.0
        total_credit = round(abs(running_bal), 2) if running_bal < 0 else 0.0

        for ev in events:
            tx_date, _, _, entry_type, proj_code, ref_no, desc, mode, debit, credit, notes = ev
            if from_date and tx_date < from_date:
                continue
            if to_date and tx_date > to_date:
                continue
            running_bal = round(running_bal + debit - credit, 2)
            total_debit = round(total_debit + debit, 2)
            total_credit = round(total_credit + credit, 2)
            rows.append(
                [
                    tx_date.isoformat(),
                    entry_type,
                    proj_code,
                    ref_no,
                    desc,
                    mode,
                    debit,
                    credit,
                    running_bal,
                    notes,
                ]
            )

        rows.append(
            [
                to_date.isoformat() if to_date else date.today().isoformat(),
                "Closing Balance",
                "",
                "",
                vendor.name,
                "",
                total_debit,
                total_credit,
                round(running_bal, 2),
                "Payable to Party" if running_bal >= 0 else "Advance Receivable from Party",
            ]
        )

        safe_slug = "".join(ch if ch.isalnum() else "_" for ch in vendor.name.strip().lower()).strip("_") or f"party_{vendor.id}"
        filename = f"spr_ledger_{safe_slug}.csv"
        return _render_csv(PARTY_LEDGER_CSV_HEADERS, rows), filename
