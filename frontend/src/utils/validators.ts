const INDIAN_MOBILE_RE = /^[6-9]\d{9}$/;
const EMAIL_RE = /^[^@\s]+@[^@\s]+\.[^@\s]+$/;
const PAN_RE = /^[A-Z]{5}[0-9]{4}[A-Z]$/;
const GSTIN_RE = /^[0-9]{2}[A-Z]{5}[0-9]{4}[A-Z][1-9A-Z]Z[0-9A-Z]$/;
const IFSC_RE = /^[A-Z]{4}0[A-Z0-9]{6}$/;
const AADHAAR_LAST4_RE = /^(?:X{4}-?X{4}-?)?(\d{4})$/i;

/**
 * Clean a phone input string on change/paste:
 * preserves a typed +91 or 0 prefix until 10 mobile digits are entered,
 * then normalizes cleanly to 10 digits without allowing oversized entry.
 */
export function sanitizeIndianMobileInput(raw: string): string {
  const trimmed = raw.trimStart();
  const hasPlus = trimmed.startsWith("+");
  const digits = trimmed.replace(/\D/g, "");

  if (hasPlus) {
    if (digits.startsWith("91") && digits.length >= 12) {
      return digits.slice(2, 12);
    }
    return `+${digits.slice(0, 12)}`;
  }

  if (digits.startsWith("0")) {
    if (digits.length >= 11) {
      return digits.slice(1, 11);
    }
    return digits;
  }

  if (digits.length === 12 && digits.startsWith("91")) {
    return digits.slice(2);
  }
  return digits.slice(0, 10);
}

/** Normalize and validate a required 10-digit Indian mobile number (starts with 6-9). */
export function validateIndianMobile(
  raw: string,
  label = "Mobile number"
): { value: string; error: string | null } {
  const trimmed = raw.trim();
  if (!trimmed) {
    return { value: "", error: `${label} is required.` };
  }
  let digits = trimmed.replace(/[\s\-().]+/g, "");
  if (digits.startsWith("+")) {
    digits = digits.slice(1);
  }
  if (!/^\d+$/.test(digits)) {
    return {
      value: "",
      error: `${label} can contain digits only (10-digit mobile starting with 6-9).`,
    };
  }
  if (digits.length === 12 && digits.startsWith("91")) {
    digits = digits.slice(2);
  } else if (digits.length === 11 && digits.startsWith("0")) {
    digits = digits.slice(1);
  }
  if (!INDIAN_MOBILE_RE.test(digits)) {
    return {
      value: "",
      error: `Enter a valid 10-digit Indian ${label.toLowerCase()} starting with 6-9.`,
    };
  }
  return { value: digits, error: null };
}

/** Validate an optional 10-digit Indian mobile number. */
export function validateOptionalIndianMobile(
  raw: string,
  label = "Mobile number"
): { value: string | null; error: string | null } {
  if (!raw.trim()) {
    return { value: null, error: null };
  }
  const res = validateIndianMobile(raw, label);
  return { value: res.error ? null : res.value, error: res.error };
}

/** Validate an optional email address. */
export function validateOptionalEmail(
  raw: string,
  label = "Email"
): { value: string | null; error: string | null } {
  const cleaned = raw.trim().toLowerCase();
  if (!cleaned) {
    return { value: null, error: null };
  }
  if (cleaned.length > 255 || !EMAIL_RE.test(cleaned)) {
    return {
      value: null,
      error: `Enter a valid ${label.toLowerCase()} (e.g. name@company.com).`,
    };
  }
  return { value: cleaned, error: null };
}

/** Validate an optional 10-character Indian PAN. */
export function validateOptionalPan(
  raw: string,
  label = "PAN"
): { value: string | null; error: string | null } {
  const cleaned = raw.trim().toUpperCase();
  if (!cleaned) {
    return { value: null, error: null };
  }
  if (!PAN_RE.test(cleaned)) {
    return {
      value: null,
      error: `Enter a valid 10-character ${label} (e.g. ABCDE1234F).`,
    };
  }
  return { value: cleaned, error: null };
}

/** Validate an optional 15-character Indian GSTIN. */
export function validateOptionalGstin(raw: string): {
  value: string | null;
  error: string | null;
} {
  const cleaned = raw.trim().toUpperCase();
  if (!cleaned) {
    return { value: null, error: null };
  }
  if (!GSTIN_RE.test(cleaned)) {
    return {
      value: null,
      error: "Enter a valid 15-character GSTIN (e.g. 09AAJFS4321K1Z8).",
    };
  }
  return { value: cleaned, error: null };
}

/** Validate an optional 11-character Bank IFSC code. */
export function validateOptionalIfsc(raw: string): {
  value: string | null;
  error: string | null;
} {
  const cleaned = raw.trim().toUpperCase();
  if (!cleaned) {
    return { value: null, error: null };
  }
  if (!IFSC_RE.test(cleaned)) {
    return {
      value: null,
      error: "Enter a valid 11-character Bank IFSC (e.g. HDFC0001245).",
    };
  }
  return { value: cleaned, error: null };
}

/** Validate an optional last-4 digits Aadhaar value (supports XXXX-XXXX-1234 or 1234). */
export function validateOptionalAadhaarLast4(raw: string): {
  value: string | null;
  error: string | null;
} {
  const cleaned = raw.trim().toUpperCase();
  if (!cleaned) {
    return { value: null, error: null };
  }
  const match = AADHAAR_LAST4_RE.exec(cleaned);
  if (!match) {
    return {
      value: null,
      error: "Enter exactly the last 4 digits of Aadhaar (e.g. 4321).",
    };
  }
  return { value: match[1], error: null };
}

/** Validate a required non-blank text field after trimming whitespace. */
export function validateRequiredText(
  raw: string,
  label: string,
  minLen = 2
): { value: string; error: string | null } {
  const cleaned = raw.trim();
  if (cleaned.length < minLen) {
    return {
      value: "",
      error: `${label} must be at least ${minLen} characters.`,
    };
  }
  return { value: cleaned, error: null };
}
