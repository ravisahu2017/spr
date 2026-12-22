import re

_INDIAN_MOBILE_RE = re.compile(r"^[6-9]\d{9}$")
_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
_PAN_RE = re.compile(r"^[A-Z]{5}[0-9]{4}[A-Z]$")
_GSTIN_RE = re.compile(r"^[0-9]{2}[A-Z]{5}[0-9]{4}[A-Z][1-9A-Z]Z[0-9A-Z]$")
_IFSC_RE = re.compile(r"^[A-Z]{4}0[A-Z0-9]{6}$")
_AADHAAR_LAST4_RE = re.compile(r"^(?:X{4}-?X{4}-?)?(\d{4})$")


def normalize_indian_mobile(value: str) -> str:
    """Normalize and validate an Indian 10-digit mobile number (starts with 6-9)."""
    raw = (value or "").strip()
    if not raw:
        raise ValueError("Mobile number is required.")

    compact = re.sub(r"[\s\-().]+", "", raw)
    if compact.startswith("+"):
        compact = compact[1:]
    if not compact.isdigit():
        raise ValueError(
            "Enter a valid 10-digit Indian mobile number (digits only, e.g. 9810200101)."
        )

    if len(compact) == 12 and compact.startswith("91"):
        compact = compact[2:]
    elif len(compact) == 11 and compact.startswith("0"):
        compact = compact[1:]

    if not _INDIAN_MOBILE_RE.fullmatch(compact):
        raise ValueError(
            "Enter a valid 10-digit Indian mobile number starting with 6-9."
        )
    return compact


def validate_optional_indian_mobile(value: str | None) -> str | None:
    """Validate optional Indian mobile number; blank strings normalize to None."""
    if value is None or not value.strip():
        return None
    return normalize_indian_mobile(value)


def validate_optional_email(value: str | None) -> str | None:
    """Validate optional email address; blank strings normalize to None."""
    if value is None or not value.strip():
        return None
    cleaned = value.strip().lower()
    if len(cleaned) > 255 or not _EMAIL_RE.fullmatch(cleaned):
        raise ValueError("Enter a valid email address (e.g. name@company.com).")
    return cleaned


def validate_optional_pan(value: str | None) -> str | None:
    """Validate optional 10-character Indian PAN; blank strings normalize to None."""
    if value is None or not value.strip():
        return None
    cleaned = value.strip().upper()
    if not _PAN_RE.fullmatch(cleaned):
        raise ValueError("Enter a valid 10-character PAN (e.g. ABCDE1234F).")
    return cleaned


def validate_optional_gstin(value: str | None) -> str | None:
    """Validate optional 15-character Indian GSTIN; blank strings normalize to None."""
    if value is None or not value.strip():
        return None
    cleaned = value.strip().upper()
    if not _GSTIN_RE.fullmatch(cleaned):
        raise ValueError(
            "Enter a valid 15-character GSTIN (e.g. 09AAJFS4321K1Z8)."
        )
    return cleaned


def validate_optional_ifsc(value: str | None) -> str | None:
    """Validate optional 11-character Bank IFSC; blank strings normalize to None."""
    if value is None or not value.strip():
        return None
    cleaned = value.strip().upper()
    if not _IFSC_RE.fullmatch(cleaned):
        raise ValueError(
            "Enter a valid 11-character Bank IFSC (e.g. HDFC0001245)."
        )
    return cleaned


def validate_optional_aadhaar_last4(value: str | None) -> str | None:
    """Validate optional last 4 digits of Aadhaar (supports XXXX-XXXX-1234 or 1234)."""
    if value is None or not value.strip():
        return None
    cleaned = value.strip().upper()
    match = _AADHAAR_LAST4_RE.fullmatch(cleaned)
    if not match:
        raise ValueError("Enter exactly the last 4 digits of Aadhaar (e.g. 4321).")
    return match.group(1)


def validate_required_text(value: str, field_label: str, min_len: int = 2) -> str:
    """Strip required text and reject whitespace-only inputs shorter than min_len."""
    cleaned = (value or "").strip()
    if len(cleaned) < min_len:
        raise ValueError(f"{field_label} must be at least {min_len} characters.")
    return cleaned


def validate_optional_min_text(
    value: str | None, field_label: str, min_len: int = 2
) -> str | None:
    """Validate optional text if non-null; blank strings normalize to None."""
    if value is None or not value.strip():
        return None
    cleaned = value.strip()
    if len(cleaned) < min_len:
        raise ValueError(f"{field_label} must be at least {min_len} characters.")
    return cleaned
