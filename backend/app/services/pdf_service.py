"""Zero-dependency PDF 1.4 builder for SPR Infra Homes branded Cost Sheets."""

from app.models.collection import BuyerPaymentResponse, DemandLetterResponse
from app.models.sales import CostSheetResponse, UnitPaymentScheduleItemResponse
from app.services.docx_service import LegalDocContent

PAGE_WIDTH = 595.0
PAGE_HEIGHT = 842.0
MARGIN_X = 40.0
CONTENT_WIDTH = PAGE_WIDTH - (2 * MARGIN_X)

_NAVY = (0.09, 0.14, 0.24)
_AMBER = (0.76, 0.38, 0.11)
_SUBTLE_BG = (0.96, 0.97, 0.98)
_BORDER = (0.83, 0.86, 0.90)
_WHITE = (1.0, 1.0, 1.0)
_DARK = (0.12, 0.16, 0.22)
_MUTED = (0.42, 0.47, 0.54)

_ONES = (
    "",
    "One",
    "Two",
    "Three",
    "Four",
    "Five",
    "Six",
    "Seven",
    "Eight",
    "Nine",
    "Ten",
    "Eleven",
    "Twelve",
    "Thirteen",
    "Fourteen",
    "Fifteen",
    "Sixteen",
    "Seventeen",
    "Eighteen",
    "Nineteen",
)
_TENS = (
    "",
    "",
    "Twenty",
    "Thirty",
    "Forty",
    "Fifty",
    "Sixty",
    "Seventy",
    "Eighty",
    "Ninety",
)


def _two_digits_words(num: int) -> str:
    if num < 20:
        return _ONES[num]
    tens, rem = divmod(num, 10)
    return f"{_TENS[tens]} {_ONES[rem]}".strip()


def _int_to_indian_words(num: int) -> str:
    if num == 0:
        return "Zero"
    parts: list[str] = []
    crore, num = divmod(num, 10_000_000)
    if crore:
        parts.append(f"{_int_to_indian_words(crore)} Crore")
    lakh, num = divmod(num, 100_000)
    if lakh:
        parts.append(f"{_two_digits_words(lakh)} Lakh")
    thousand, num = divmod(num, 1_000)
    if thousand:
        parts.append(f"{_two_digits_words(thousand)} Thousand")
    hundred, rem = divmod(num, 100)
    if hundred:
        parts.append(f"{_ONES[hundred]} Hundred")
    if rem:
        parts.append(_two_digits_words(rem))
    return " ".join(parts).strip()


def amount_to_indian_words(amount: float) -> str:
    """Convert numeric INR value to Indian Rupees words (Crores/Lakhs/Thousands)."""
    whole = int(amount)
    paise = int(round((amount - whole) * 100))
    words = f"Indian Rupees {_int_to_indian_words(whole)}"
    if paise > 0:
        words += f" and {_two_digits_words(paise)} Paise"
    return f"{words} Only"


def _format_inr(amount: float) -> str:
    """Format a rupee amount using Indian comma grouping (ASCII safe for Type1 fonts)."""
    neg = amount < 0
    val = abs(amount)
    whole_str, frac_str = f"{val:.2f}".split(".")
    if len(whole_str) > 3:
        last3 = whole_str[-3:]
        rest = whole_str[:-3]
        groups: list[str] = []
        while len(rest) > 2:
            groups.insert(0, rest[-2:])
            rest = rest[:-2]
        if rest:
            groups.insert(0, rest)
        formatted = ",".join(groups) + "," + last3
    else:
        formatted = whole_str
    prefix = "-Rs. " if neg else "Rs. "
    return f"{prefix}{formatted}.{frac_str}"


def _pdf_escape(text: str) -> str:
    sanitized = text.replace("₹", "Rs. ").encode("latin-1", "replace").decode("latin-1")
    return sanitized.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def _truncate(text: str, max_chars: int) -> str:
    if len(text) <= max_chars:
        return text
    return text[: max_chars - 3] + "..."


class _PdfCanvas:
    """Minimal multi-page PDF 1.4 canvas using Helvetica Type1 fonts."""

    def __init__(self) -> None:
        self.pages: list[list[str]] = [[]]
        self.y = PAGE_HEIGHT - 44.0

    @property
    def cmds(self) -> list[str]:
        return self.pages[-1]

    def new_page(self) -> None:
        self.pages.append([])
        self.y = PAGE_HEIGHT - 48.0

    def rect(
        self,
        x: float,
        y_bottom: float,
        w: float,
        h: float,
        fill_rgb: tuple[float, float, float] | None = None,
        stroke_rgb: tuple[float, float, float] | None = None,
        line_width: float = 0.6,
    ) -> None:
        self.cmds.append("q")
        self.cmds.append(f"{line_width:.2f} w")
        if fill_rgb:
            self.cmds.append(f"{fill_rgb[0]:.3f} {fill_rgb[1]:.3f} {fill_rgb[2]:.3f} rg")
        if stroke_rgb:
            self.cmds.append(f"{stroke_rgb[0]:.3f} {stroke_rgb[1]:.3f} {stroke_rgb[2]:.3f} RG")
        op = "B" if (fill_rgb and stroke_rgb) else ("f" if fill_rgb else "S")
        self.cmds.append(f"{x:.2f} {y_bottom:.2f} {w:.2f} {h:.2f} re {op}")
        self.cmds.append("Q")

    def line(
        self,
        x1: float,
        y1: float,
        x2: float,
        y2: float,
        rgb: tuple[float, float, float] = (0.82, 0.85, 0.89),
        width: float = 0.6,
    ) -> None:
        self.cmds.append(
            f"q {width:.2f} w {rgb[0]:.3f} {rgb[1]:.3f} {rgb[2]:.3f} RG "
            f"{x1:.2f} {y1:.2f} m {x2:.2f} {y2:.2f} l S Q"
        )

    def text(
        self,
        x: float,
        y: float,
        value: str,
        size: float = 9.5,
        bold: bool = False,
        rgb: tuple[float, float, float] = (0.12, 0.16, 0.22),
        align_right: bool = False,
    ) -> None:
        font = "F2" if bold else "F1"
        draw_x = x
        if align_right:
            # Approximate Helvetica average glyph width (~0.52 * size) for clean right-edge alignment
            est_width = len(value) * size * 0.50
            draw_x = max(MARGIN_X, x - est_width)
        escaped = _pdf_escape(value)
        self.cmds.append(
            f"BT /{font} {size:.1f} Tf {rgb[0]:.3f} {rgb[1]:.3f} {rgb[2]:.3f} rg "
            f"1 0 0 1 {draw_x:.2f} {y:.2f} Tm ({escaped}) Tj ET"
        )

    def finalize_bytes(self) -> bytes:
        # Objects: 1=Catalog, 2=Pages, 3=Helvetica, 4=Helvetica-Bold, then pairs (Page, ContentStream)
        total_pages = len(self.pages)
        objects: list[bytes] = []

        objects.append(b"1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n")

        page_refs = " ".join(f"{5 + i * 2} 0 R" for i in range(total_pages))
        objects.append(
            f"2 0 obj\n<< /Type /Pages /Kids [{page_refs}] /Count {total_pages} >>\nendobj\n".encode("latin-1")
        )
        objects.append(
            b"3 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>\nendobj\n"
        )
        objects.append(
            b"4 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold /Encoding /WinAnsiEncoding >>\nendobj\n"
        )

        for idx, page_cmds in enumerate(self.pages):
            page_num = idx + 1
            footer = [
                f"q 0.50 w 0.85 0.87 0.90 RG {MARGIN_X:.2f} 42.00 m {PAGE_WIDTH - MARGIN_X:.2f} 42.00 l S Q",
                (
                    f"BT /F1 7.5 Tf 0.45 0.49 0.55 rg 1 0 0 1 {MARGIN_X:.2f} 29.00 Tm "
                    f"(SPR Infra Homes ERP | Prices & GST subject to statutory terms at allotment. | Page {page_num} of {total_pages}) Tj ET"
                ),
            ]
            stream_data = "\n".join(page_cmds + footer).encode("latin-1")
            page_obj_num = 5 + idx * 2
            content_obj_num = 6 + idx * 2
            page_obj = (
                f"{page_obj_num} 0 obj\n"
                f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {int(PAGE_WIDTH)} {int(PAGE_HEIGHT)}] "
                f"/Resources << /Font << /F1 3 0 R /F2 4 0 R >> >> /Contents {content_obj_num} 0 R >>\n"
                f"endobj\n"
            ).encode("latin-1")
            content_obj = (
                f"{content_obj_num} 0 obj\n<< /Length {len(stream_data)} >>\nstream\n".encode("latin-1")
                + stream_data
                + b"\nendstream\nendobj\n"
            )
            objects.append(page_obj)
            objects.append(content_obj)

        out = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
        offsets: list[int] = [0]
        for obj in objects:
            offsets.append(len(out))
            out.extend(obj)

        xref_offset = len(out)
        out.extend(f"xref\n0 {len(offsets)}\n".encode("latin-1"))
        out.extend(b"0000000000 65535 f \n")
        for off in offsets[1:]:
            out.extend(f"{off:010d} 00000 n \n".encode("latin-1"))

        out.extend(
            (
                f"trailer\n<< /Size {len(offsets)} /Root 1 0 R >>\n"
                f"startxref\n{xref_offset}\n%%EOF\n"
            ).encode("latin-1")
        )
        return bytes(out)


def _draw_spr_banner(
    pdf: "_PdfCanvas",
    doc_subtitle: str,
    right_title: str,
    right_line1: str,
    right_line2: str,
) -> float:
    """Render shared SPR Infra Homes top PDF banner and return y below it."""
    banner_h = 66.0
    pdf.rect(MARGIN_X, PAGE_HEIGHT - 36.0 - banner_h, CONTENT_WIDTH, banner_h, fill_rgb=_NAVY)
    pdf.text(MARGIN_X + 16, PAGE_HEIGHT - 60.0, "SPR INFRA HOMES", size=16.0, bold=True, rgb=_WHITE)
    pdf.text(
        MARGIN_X + 16,
        PAGE_HEIGHT - 77.0,
        "Ghaziabad Residential & Commercial Developments",
        size=8.5,
        rgb=(0.82, 0.87, 0.94),
    )
    pdf.text(MARGIN_X + 16, PAGE_HEIGHT - 91.0, doc_subtitle, size=8.5, bold=True, rgb=(0.98, 0.78, 0.55))
    pdf.text(PAGE_WIDTH - MARGIN_X - 16, PAGE_HEIGHT - 60.0, right_title, size=10.5, bold=True, rgb=_WHITE, align_right=True)
    pdf.text(PAGE_WIDTH - MARGIN_X - 16, PAGE_HEIGHT - 76.0, right_line1, size=8.5, rgb=(0.85, 0.89, 0.95), align_right=True)
    pdf.text(PAGE_WIDTH - MARGIN_X - 16, PAGE_HEIGHT - 90.0, right_line2, size=8.5, rgb=(0.85, 0.89, 0.95), align_right=True)
    return PAGE_HEIGHT - 36.0 - banner_h - 14.0


def build_cost_sheet_pdf(
    cost_sheet: CostSheetResponse,
    schedule: list[UnitPaymentScheduleItemResponse],
) -> bytes:
    """Render a branded SPR Infra Homes PDF quotation & optional payment schedule."""
    pdf = _PdfCanvas()
    navy, amber, subtle_bg, border, white, dark, muted = (
        _NAVY, _AMBER, _SUBTLE_BG, _BORDER, _WHITE, _DARK, _MUTED
    )
    valid_text = (
        f"Valid Until: {cost_sheet.valid_until.strftime('%d-%b-%Y')}"
        if cost_sheet.valid_until
        else f"Prepared By: {cost_sheet.created_by_name}"
    )
    y_top = _draw_spr_banner(
        pdf,
        "OFFICIAL UNIT COST SHEET & PAYMENT QUOTE",
        f"Quote #: {cost_sheet.quote_number}",
        f"Date: {cost_sheet.created_at.strftime('%d-%b-%Y')}",
        valid_text,
    )
    box_h = 84.0
    pdf.rect(MARGIN_X, y_top - box_h, CONTENT_WIDTH, box_h, fill_rgb=subtle_bg, stroke_rgb=border)

    col2_x = MARGIN_X + (CONTENT_WIDTH / 2.0) + 8.0
    pdf.text(MARGIN_X + 12, y_top - 17, "PROJECT & UNIT DETAILS", size=8.0, bold=True, rgb=amber)
    pdf.text(col2_x, y_top - 17, "PROSPECT & AREA SPECS", size=8.0, bold=True, rgb=amber)

    pdf.text(MARGIN_X + 12, y_top - 33, f"Project: {_truncate(cost_sheet.project_name, 34)}", size=9.0, bold=True, rgb=dark)
    pdf.text(
        MARGIN_X + 12,
        y_top - 47,
        f"Unit: {cost_sheet.unit_number} ({cost_sheet.unit_type.value.upper().replace('_', ' ')})",
        size=9.0,
        rgb=dark,
    )
    pdf.text(MARGIN_X + 12, y_top - 61, f"Floor: {cost_sheet.floor_name}", size=9.0, rgb=dark)
    pdf.text(MARGIN_X + 12, y_top - 75, f"Facing: {cost_sheet.facing or 'Standard'}", size=9.0, rgb=muted)

    prospect_line = cost_sheet.prospect_name or "Walk-in / General Quote"
    if cost_sheet.prospect_phone:
        prospect_line = f"{prospect_line} ({cost_sheet.prospect_phone})"
    pdf.text(col2_x, y_top - 33, f"Prospect: {_truncate(prospect_line, 34)}", size=9.0, bold=True, rgb=dark)
    pdf.text(col2_x, y_top - 47, f"Super Built-Up Area: {cost_sheet.unit_area_sqft:,.0f} sq.ft", size=9.0, rgb=dark)
    pdf.text(col2_x, y_top - 61, f"Carpet Area: {cost_sheet.carpet_area_sqft:,.0f} sq.ft", size=9.0, rgb=dark)
    rate_note = f"Effective Rate: Rs. {cost_sheet.effective_rate_per_sqft:,.2f} / sq.ft"
    pdf.text(col2_x, y_top - 75, rate_note, size=9.0, rgb=muted)

    # Itemized Cost Breakdown Table
    y_curr = y_top - box_h - 18.0
    pdf.text(MARGIN_X, y_curr, "ITEMIZED PRICING BREAKDOWN", size=9.5, bold=True, rgb=navy)
    y_curr -= 10.0

    # Table Header
    row_h = 22.0
    pdf.rect(MARGIN_X, y_curr - row_h, CONTENT_WIDTH, row_h, fill_rgb=navy)
    pdf.text(MARGIN_X + 12, y_curr - 14.5, "Particulars", size=8.5, bold=True, rgb=white)
    pdf.text(MARGIN_X + 275, y_curr - 14.5, "Computation / Basis", size=8.5, bold=True, rgb=white)
    pdf.text(PAGE_WIDTH - MARGIN_X - 12, y_curr - 14.5, "Amount (INR)", size=8.5, bold=True, rgb=white, align_right=True)
    y_curr -= row_h

    rows: list[tuple[str, str, str, bool]] = [
        (
            "Basic Unit Consideration",
            f"{cost_sheet.unit_area_sqft:,.0f} sq.ft x Rs. {cost_sheet.effective_rate_per_sqft:,.2f}",
            _format_inr(cost_sheet.base_price),
            False,
        ),
    ]
    if cost_sheet.discount_amount > 0:
        rows.append(
            (
                "Less: Negotiated Discount",
                "Special booking discount",
                f"-{_format_inr(cost_sheet.discount_amount)}",
                False,
            )
        )
    rows.extend(
        [
            ("Preferred Location Charges (PLC)", "Floor / park / corner premium", _format_inr(cost_sheet.plc_amount), False),
            ("Parking Charges", "Allotted covered/stilt slot", _format_inr(cost_sheet.parking_charges), False),
            ("Taxable Subtotal", "Consideration + PLC + Parking - Discount", _format_inr(cost_sheet.taxable_subtotal), True),
            (
                f"Goods & Services Tax (GST @ {cost_sheet.gst_percentage:g}%)",
                f"{cost_sheet.gst_percentage:g}% on taxable subtotal",
                _format_inr(cost_sheet.gst_amount),
                False,
            ),
            ("Maintenance Deposit", "Interest-free corpus / maintenance deposit", _format_inr(cost_sheet.maintenance_deposit), False),
        ]
    )

    for idx, (label, basis, amt, is_bold) in enumerate(rows):
        bg = subtle_bg if idx % 2 == 1 else white
        pdf.rect(MARGIN_X, y_curr - row_h, CONTENT_WIDTH, row_h, fill_rgb=bg, stroke_rgb=border)
        pdf.text(MARGIN_X + 12, y_curr - 14.5, label, size=8.8, bold=is_bold, rgb=dark)
        pdf.text(MARGIN_X + 275, y_curr - 14.5, _truncate(basis, 36), size=8.2, rgb=muted)
        pdf.text(PAGE_WIDTH - MARGIN_X - 12, y_curr - 14.5, amt, size=8.8, bold=is_bold, rgb=dark, align_right=True)
        y_curr -= row_h

    # Total Payable Highlight Row
    total_h = 28.0
    pdf.rect(MARGIN_X, y_curr - total_h, CONTENT_WIDTH, total_h, fill_rgb=(0.98, 0.94, 0.89), stroke_rgb=amber, line_width=1.0)
    pdf.text(MARGIN_X + 12, y_curr - 17.5, "TOTAL PAYABLE (INCLUSIVE OF GST & MAINTENANCE DEPOSIT)", size=9.5, bold=True, rgb=navy)
    pdf.text(PAGE_WIDTH - MARGIN_X - 12, y_curr - 17.5, _format_inr(cost_sheet.total_payable), size=11.0, bold=True, rgb=amber, align_right=True)
    y_curr -= total_h

    if cost_sheet.notes:
        y_curr -= 14.0
        pdf.text(MARGIN_X, y_curr, f"Notes: {_truncate(cost_sheet.notes, 92)}", size=8.3, rgb=muted)
        y_curr -= 8.0

    # Payment Schedule Section (if assigned)
    if schedule:
        y_curr -= 20.0
        if y_curr < 140.0:
            pdf.new_page()
            y_curr = pdf.y

        plan_title = schedule[0].template_name
        plan_mode = "Construction-Linked Plan (CLP)" if schedule[0].plan_type.value == "clp" else "Time-Linked Schedule"
        pdf.text(MARGIN_X, y_curr, f"PAYMENT SCHEDULE: {_truncate(plan_title, 44)} ({plan_mode})", size=9.5, bold=True, rgb=navy)
        y_curr -= 10.0

        def draw_schedule_header(y_pos: float) -> float:
            pdf.rect(MARGIN_X, y_pos - 20.0, CONTENT_WIDTH, 20.0, fill_rgb=navy)
            pdf.text(MARGIN_X + 8, y_pos - 13.0, "#", size=8.0, bold=True, rgb=white)
            pdf.text(MARGIN_X + 28, y_pos - 13.0, "Installment Milestone", size=8.0, bold=True, rgb=white)
            pdf.text(MARGIN_X + 235, y_pos - 13.0, "Linked Stage / Due Date", size=8.0, bold=True, rgb=white)
            pdf.text(MARGIN_X + 388, y_pos - 13.0, "%", size=8.0, bold=True, rgb=white, align_right=True)
            pdf.text(PAGE_WIDTH - MARGIN_X - 10, y_pos - 13.0, "Amount (INR)", size=8.0, bold=True, rgb=white, align_right=True)
            return y_pos - 20.0

        y_curr = draw_schedule_header(y_curr)
        s_row_h = 19.0
        for idx, item in enumerate(schedule):
            if y_curr - s_row_h < 62.0:
                pdf.new_page()
                y_curr = draw_schedule_header(pdf.y)

            bg = subtle_bg if idx % 2 == 1 else white
            pdf.rect(MARGIN_X, y_curr - s_row_h, CONTENT_WIDTH, s_row_h, fill_rgb=bg, stroke_rgb=border)

            trigger = item.linked_milestone_label or item.construction_stage_name or (
                item.target_due_date.strftime("%d-%b-%Y") if item.target_due_date else (
                    f"Day {item.days_from_booking}" if item.days_from_booking is not None else "Booking"
                )
            )
            if item.linked_milestone_completion_percentage is not None:
                trigger = f"{trigger} ({item.linked_milestone_completion_percentage}%)"

            pdf.text(MARGIN_X + 8, y_curr - 12.5, str(item.sequence_order), size=8.2, rgb=muted)
            pdf.text(MARGIN_X + 28, y_curr - 12.5, _truncate(item.label, 38), size=8.3, bold=True, rgb=dark)
            pdf.text(MARGIN_X + 235, y_curr - 12.5, _truncate(trigger, 32), size=8.0, rgb=muted)
            pdf.text(MARGIN_X + 388, y_curr - 12.5, f"{item.percentage:g}%", size=8.2, rgb=dark, align_right=True)
            pdf.text(PAGE_WIDTH - MARGIN_X - 10, y_curr - 12.5, _format_inr(item.amount_due), size=8.3, bold=True, rgb=dark, align_right=True)
            y_curr -= s_row_h

    return pdf.finalize_bytes()


def build_demand_letter_pdf(
    demand: DemandLetterResponse,
    total_unit_cost: float,
    cumulative_received: float,
) -> bytes:
    """Render a branded SPR Infra Homes Payment Demand Letter PDF."""
    pdf = _PdfCanvas()
    y_top = _draw_spr_banner(
        pdf,
        "CONSTRUCTION-LINKED PAYMENT DEMAND LETTER",
        f"Demand #: {demand.demand_number}",
        f"Issue Date: {demand.demand_date.strftime('%d-%b-%Y')}",
        f"Due Date: {demand.due_date.strftime('%d-%b-%Y')}",
    )

    box_h = 84.0
    pdf.rect(MARGIN_X, y_top - box_h, CONTENT_WIDTH, box_h, fill_rgb=_SUBTLE_BG, stroke_rgb=_BORDER)
    col2_x = MARGIN_X + (CONTENT_WIDTH / 2.0) + 8.0
    pdf.text(MARGIN_X + 12, y_top - 17, "ALLOTTEE / BUYER DETAILS", size=8.0, bold=True, rgb=_AMBER)
    pdf.text(col2_x, y_top - 17, "PROJECT & UNIT ALLOCATION", size=8.0, bold=True, rgb=_AMBER)

    pdf.text(MARGIN_X + 12, y_top - 33, f"Buyer: {_truncate(demand.buyer_name, 34)}", size=9.2, bold=True, rgb=_DARK)
    pdf.text(MARGIN_X + 12, y_top - 47, f"Mobile: {demand.buyer_phone or 'On Record'}", size=8.8, rgb=_DARK)
    pdf.text(MARGIN_X + 12, y_top - 62, f"Address: {_truncate(demand.buyer_address or 'Ghaziabad, UP', 38)}", size=8.4, rgb=_MUTED)

    pdf.text(col2_x, y_top - 33, f"Project: {_truncate(demand.project_name, 34)}", size=9.2, bold=True, rgb=_DARK)
    pdf.text(col2_x, y_top - 47, f"Unit: {demand.unit_number} ({demand.floor_name})", size=8.8, rgb=_DARK)
    pdf.text(col2_x, y_top - 62, f"Project Code: {demand.project_code}", size=8.4, rgb=_MUTED)

    y_curr = y_top - box_h - 20.0
    pdf.text(
        MARGIN_X,
        y_curr,
        "Subject: Intimation of Construction Milestone Completion & Installment Payment Demand",
        size=10.0,
        bold=True,
        rgb=_NAVY,
    )
    y_curr -= 18.0
    pdf.text(
        MARGIN_X,
        y_curr,
        f"Milestone Reached: {_truncate(demand.milestone_label, 72)} (100% Completed & Verified)",
        size=9.2,
        bold=True,
        rgb=(0.10, 0.45, 0.24),
    )
    y_curr -= 22.0

    # Account Summary Table
    row_h = 22.0
    pdf.rect(MARGIN_X, y_curr - row_h, CONTENT_WIDTH, row_h, fill_rgb=_NAVY)
    pdf.text(MARGIN_X + 12, y_curr - 14.5, "Account Statement Summary", size=8.5, bold=True, rgb=_WHITE)
    pdf.text(PAGE_WIDTH - MARGIN_X - 12, y_curr - 14.5, "Amount (INR)", size=8.5, bold=True, rgb=_WHITE, align_right=True)
    y_curr -= row_h

    summary_rows = [
        ("Total Agreed Unit Consideration (per Cost Sheet)", _format_inr(total_unit_cost), False),
        ("Cumulative Payments Received to Date", _format_inr(cumulative_received), False),
        ("Current Milestone Installment Demand", _format_inr(demand.demand_amount), True),
        ("Already Settled Against This Demand", _format_inr(demand.amount_paid), False),
    ]
    for idx, (label, val, is_bold) in enumerate(summary_rows):
        bg = _SUBTLE_BG if idx % 2 == 1 else _WHITE
        pdf.rect(MARGIN_X, y_curr - row_h, CONTENT_WIDTH, row_h, fill_rgb=bg, stroke_rgb=_BORDER)
        pdf.text(MARGIN_X + 12, y_curr - 14.5, label, size=8.8, bold=is_bold, rgb=_DARK)
        pdf.text(PAGE_WIDTH - MARGIN_X - 12, y_curr - 14.5, val, size=8.8, bold=is_bold, rgb=_DARK, align_right=True)
        y_curr -= row_h

    due_h = 28.0
    pdf.rect(MARGIN_X, y_curr - due_h, CONTENT_WIDTH, due_h, fill_rgb=(0.98, 0.94, 0.89), stroke_rgb=_AMBER, line_width=1.0)
    pdf.text(MARGIN_X + 12, y_curr - 17.5, f"NET INSTALLMENT PAYABLE BY {demand.due_date.strftime('%d-%b-%Y')}", size=9.5, bold=True, rgb=_NAVY)
    pdf.text(PAGE_WIDTH - MARGIN_X - 12, y_curr - 17.5, _format_inr(demand.balance_remaining), size=11.0, bold=True, rgb=_AMBER, align_right=True)
    y_curr -= due_h + 20.0

    # Payment instructions
    inst_h = 72.0
    pdf.rect(MARGIN_X, y_curr - inst_h, CONTENT_WIDTH, inst_h, fill_rgb=_SUBTLE_BG, stroke_rgb=_BORDER)
    pdf.text(MARGIN_X + 12, y_curr - 16, "PAYMENT REMITTANCE INSTRUCTIONS", size=8.5, bold=True, rgb=_NAVY)
    pdf.text(MARGIN_X + 12, y_curr - 31, "Beneficiary: SPR Infra Homes Pvt. Ltd. | Payment Modes: NEFT / RTGS / Cheque / UPI", size=8.5, rgb=_DARK)
    pdf.text(MARGIN_X + 12, y_curr - 45, f"Please quote Unit {demand.unit_number} & Demand #{demand.demand_number} in remittance remarks.", size=8.5, rgb=_MUTED)
    pdf.text(MARGIN_X + 12, y_curr - 59, "Accounts Desk, SPR Infra Homes, Ghaziabad (Uttar Pradesh)", size=8.3, rgb=_MUTED)

    y_curr -= inst_h + 44.0
    pdf.line(PAGE_WIDTH - MARGIN_X - 170, y_curr, PAGE_WIDTH - MARGIN_X, y_curr, rgb=_DARK, width=0.8)
    pdf.text(PAGE_WIDTH - MARGIN_X, y_curr - 14, "Authorized Signatory (SPR Infra Homes)", size=8.5, bold=True, rgb=_NAVY, align_right=True)
    return pdf.finalize_bytes()


def build_payment_receipt_pdf(
    payment: BuyerPaymentResponse,
    total_unit_cost: float,
    cumulative_received: float,
) -> bytes:
    """Render a sequential numbered SPR Infra Homes Payment Receipt PDF."""
    pdf = _PdfCanvas()
    y_top = _draw_spr_banner(
        pdf,
        "OFFICIAL ACKNOWLEDGEMENT & PAYMENT RECEIPT",
        f"Receipt #: {payment.receipt_number}",
        f"Date: {payment.payment_date.strftime('%d-%b-%Y')}",
        f"Unit: {payment.unit_number} ({payment.project_code})",
    )

    box_h = 84.0
    pdf.rect(MARGIN_X, y_top - box_h, CONTENT_WIDTH, box_h, fill_rgb=_SUBTLE_BG, stroke_rgb=_BORDER)
    col2_x = MARGIN_X + (CONTENT_WIDTH / 2.0) + 8.0
    pdf.text(MARGIN_X + 12, y_top - 17, "RECEIVED WITH THANKS FROM", size=8.0, bold=True, rgb=_AMBER)
    pdf.text(col2_x, y_top - 17, "UNIT & PROJECT REFERENCE", size=8.0, bold=True, rgb=_AMBER)

    pdf.text(MARGIN_X + 12, y_top - 33, f"Buyer: {_truncate(payment.buyer_name, 34)}", size=9.2, bold=True, rgb=_DARK)
    pdf.text(MARGIN_X + 12, y_top - 47, f"Mobile: {payment.buyer_phone or 'On Record'}", size=8.8, rgb=_DARK)
    pdf.text(MARGIN_X + 12, y_top - 62, f"PAN: {payment.buyer_pan or '-'}", size=8.5, rgb=_MUTED)
    pdf.text(MARGIN_X + 12, y_top - 75, f"Address: {_truncate(payment.buyer_address or 'Ghaziabad, UP', 36)}", size=8.2, rgb=_MUTED)

    pdf.text(col2_x, y_top - 33, f"Project: {_truncate(payment.project_name, 34)}", size=9.2, bold=True, rgb=_DARK)
    pdf.text(col2_x, y_top - 47, f"Unit: {payment.unit_number} · {payment.floor_name}", size=8.8, rgb=_DARK)
    pdf.text(col2_x, y_top - 62, f"Against Demand: {payment.demand_number or 'On-Account / General'}", size=8.5, rgb=_MUTED)
    pdf.text(col2_x, y_top - 75, f"Recorded By: {payment.recorded_by_name}", size=8.2, rgb=_MUTED)

    y_curr = y_top - box_h - 18.0
    pdf.text(MARGIN_X, y_curr, "PAYMENT INSTRUMENT & RECEIPT DETAILS", size=9.5, bold=True, rgb=_NAVY)
    y_curr -= 10.0

    row_h = 22.0
    mode_label = payment.payment_mode.value.upper().replace("_", " / ")
    rows = [
        ("Payment Mode", mode_label),
        ("Instrument / UTR Reference", payment.reference_number or "Direct Settlement"),
        ("Drawee / Remitting Bank", payment.bank_name or "-"),
        ("Amount Received (Figures)", _format_inr(payment.amount_received)),
        ("Amount in Words", _truncate(amount_to_indian_words(payment.amount_received), 74)),
        ("Cumulative Received for Unit", _format_inr(cumulative_received)),
        ("Remaining Unit Receivable", _format_inr(max(0.0, total_unit_cost - cumulative_received))),
    ]
    for idx, (label, val) in enumerate(rows):
        bg = _SUBTLE_BG if idx % 2 == 1 else _WHITE
        pdf.rect(MARGIN_X, y_curr - row_h, CONTENT_WIDTH, row_h, fill_rgb=bg, stroke_rgb=_BORDER)
        pdf.text(MARGIN_X + 12, y_curr - 14.5, label, size=8.8, bold=(idx in {3, 4}), rgb=_DARK)
        pdf.text(MARGIN_X + 195, y_curr - 14.5, val, size=8.6, bold=(idx == 3), rgb=(_AMBER if idx == 3 else _DARK))
        y_curr -= row_h

    if payment.notes:
        y_curr -= 14.0
        pdf.text(MARGIN_X, y_curr, f"Remarks: {_truncate(payment.notes, 88)}", size=8.3, rgb=_MUTED)

    y_curr -= 48.0
    pdf.text(MARGIN_X, y_curr - 14, "Note: Cheque/draft payments subject to realization.", size=8.2, rgb=_MUTED)
    pdf.line(PAGE_WIDTH - MARGIN_X - 180, y_curr, PAGE_WIDTH - MARGIN_X, y_curr, rgb=_DARK, width=0.8)
    pdf.text(PAGE_WIDTH - MARGIN_X, y_curr - 14, "Authorized Signatory (Accounts, SPR Infra Homes)", size=8.5, bold=True, rgb=_NAVY, align_right=True)
    return pdf.finalize_bytes()


def _wrap_text(text: str, max_chars: int = 88) -> list[str]:
    words = text.split()
    if not words:
        return [""]
    lines: list[str] = []
    curr = words[0]
    for w in words[1:]:
        if len(curr) + 1 + len(w) <= max_chars:
            curr = f"{curr} {w}"
        else:
            lines.append(curr)
            curr = w
    lines.append(curr)
    return lines


def build_legal_document_pdf(content: LegalDocContent) -> bytes:
    """Render any of the 5 core legal documents into a multi-page branded PDF 1.4."""
    pdf = _PdfCanvas()
    y_curr = _draw_spr_banner(
        pdf,
        content.doc_subtitle,
        f"Ref: {content.document_number} (v{content.version})",
        f"Date: {content.issue_date_str}",
        f"Project: {content.project_code}",
    )

    def ensure_space(needed: float) -> None:
        nonlocal y_curr
        if y_curr - needed < 64.0:
            pdf.new_page()
            y_curr = pdf.y

    pdf.text(MARGIN_X, y_curr - 6, content.doc_title.upper(), size=12.0, bold=True, rgb=_AMBER)
    y_curr -= 22.0

    # Recipient box
    rec_h = max(48.0, 22.0 + len(content.recipient_lines) * 13.0)
    ensure_space(rec_h + 12.0)
    pdf.rect(MARGIN_X, y_curr - rec_h, CONTENT_WIDTH, rec_h, fill_rgb=_SUBTLE_BG, stroke_rgb=_BORDER)
    pdf.text(MARGIN_X + 12, y_curr - 15, content.recipient_heading, size=8.5, bold=True, rgb=_AMBER)
    ry = y_curr - 29.0
    for rline in content.recipient_lines:
        pdf.text(MARGIN_X + 12, ry, _truncate(rline, 92), size=8.8, rgb=_DARK)
        ry -= 13.0
    y_curr -= rec_h + 14.0

    if content.subject_line:
        ensure_space(22.0)
        for sline in _wrap_text(f"Subject: {content.subject_line}", 86):
            pdf.text(MARGIN_X, y_curr, sline, size=9.4, bold=True, rgb=_NAVY)
            y_curr -= 13.0
        y_curr -= 6.0

    if content.particulars:
        ensure_space(40.0)
        pdf.text(MARGIN_X, y_curr, "KEY UNIT & TRANSACTION PARTICULARS", size=9.0, bold=True, rgb=_NAVY)
        y_curr -= 8.0
        row_h = 18.0
        for idx, (k, v) in enumerate(content.particulars):
            ensure_space(row_h + 4.0)
            bg = _SUBTLE_BG if idx % 2 == 1 else _WHITE
            pdf.rect(MARGIN_X, y_curr - row_h, CONTENT_WIDTH, row_h, fill_rgb=bg, stroke_rgb=_BORDER)
            pdf.text(MARGIN_X + 10, y_curr - 12.5, _truncate(k, 36), size=8.4, bold=True, rgb=_DARK)
            pdf.text(MARGIN_X + 205, y_curr - 12.5, _truncate(v, 60), size=8.4, rgb=_DARK)
            y_curr -= row_h
        y_curr -= 14.0

    if content.clauses:
        ensure_space(28.0)
        pdf.text(MARGIN_X, y_curr, "TERMS, COVENANTS & ACKNOWLEDGEMENTS", size=9.0, bold=True, rgb=_NAVY)
        y_curr -= 14.0
        for idx, clause in enumerate(content.clauses, start=1):
            wrapped = _wrap_text(f"{idx}. {clause}", 94)
            ensure_space(len(wrapped) * 12.5 + 6.0)
            for wline in wrapped:
                pdf.text(MARGIN_X + 4, y_curr, wline, size=8.5, rgb=_DARK)
                y_curr -= 12.5
            y_curr -= 3.0
        y_curr -= 8.0

    for sec_table in content.tables:
        if not sec_table.rows:
            continue
        ensure_space(48.0)
        pdf.text(MARGIN_X, y_curr, sec_table.title.upper(), size=9.0, bold=True, rgb=_NAVY)
        y_curr -= 8.0
        col_w = CONTENT_WIDTH / max(1, len(sec_table.headers))
        hdr_h = 19.0
        pdf.rect(MARGIN_X, y_curr - hdr_h, CONTENT_WIDTH, hdr_h, fill_rgb=_NAVY)
        for c_idx, h in enumerate(sec_table.headers):
            pdf.text(MARGIN_X + c_idx * col_w + 8, y_curr - 12.5, _truncate(h, 24), size=8.0, bold=True, rgb=_WHITE)
        y_curr -= hdr_h

        for r_idx, row in enumerate(sec_table.rows):
            ensure_space(20.0)
            bg = _SUBTLE_BG if r_idx % 2 == 1 else _WHITE
            pdf.rect(MARGIN_X, y_curr - 18.0, CONTENT_WIDTH, 18.0, fill_rgb=bg, stroke_rgb=_BORDER)
            for c_idx, val in enumerate(row):
                pdf.text(MARGIN_X + c_idx * col_w + 8, y_curr - 12.0, _truncate(val, 26), size=8.0, rgb=_DARK)
            y_curr -= 18.0
        y_curr -= 14.0

    ensure_space(64.0)
    y_curr -= 28.0
    pdf.line(MARGIN_X, y_curr, MARGIN_X + 185, y_curr, rgb=_DARK, width=0.8)
    pdf.line(PAGE_WIDTH - MARGIN_X - 205, y_curr, PAGE_WIDTH - MARGIN_X, y_curr, rgb=_DARK, width=0.8)
    pdf.text(MARGIN_X, y_curr - 13, _truncate(content.buyer_signatory, 36), size=8.3, bold=True, rgb=_NAVY)
    pdf.text(PAGE_WIDTH - MARGIN_X, y_curr - 13, _truncate(content.builder_signatory, 40), size=8.3, bold=True, rgb=_NAVY, align_right=True)
    return pdf.finalize_bytes()
