from dataclasses import dataclass
import json
import logging
import re
from typing import Protocol
from urllib.error import URLError
from urllib.parse import quote
from urllib.request import Request, urlopen
from uuid import uuid4

from app.core.config import settings

logger = logging.getLogger("spr.notifications")

_CURRENCY_PATTERN = re.compile(r"₹\s*[\d,]+(?:\.\d+)?")


@dataclass
class ProviderDeliveryResult:
    """Normalized delivery result returned by WhatsApp and SMS providers."""

    success: bool
    provider_name: str
    provider_message_id: str | None = None
    error_message: str | None = None


class NotificationGatewayProvider(Protocol):
    """Protocol implemented by WhatsApp Business and SMS gateway providers."""

    def send(
        self,
        *,
        phone: str,
        message: str,
        template_id: str | None = None,
    ) -> ProviderDeliveryResult: ...


def normalize_indian_phone(raw_phone: str) -> str:
    """Normalize phone into digits; prepend 91 when a 10-digit Indian mobile is given."""
    digits = re.sub(r"\D", "", raw_phone or "")
    if len(digits) == 11 and digits.startswith("0"):
        digits = digits[1:]
    if len(digits) == 10:
        return f"91{digits}"
    return digits


def build_whatsapp_deeplink(phone: str, message: str) -> str:
    """Build a sanitized WhatsApp Web / mobile deep-link (`https://wa.me/...`)."""
    normalized = normalize_indian_phone(phone)
    encoded = quote(message, safe="")
    return f"https://wa.me/{normalized}?text={encoded}"


def redact_message_for_role(message: str, recipient_role: str | None) -> str:
    """Strip financial currency figures if a message targets a Site Engineer."""
    if recipient_role != "site_engineer":
        return message
    return _CURRENCY_PATTERN.sub("[Restricted]", message)


class MockWhatsAppProvider:
    """Local dev WhatsApp Business provider that logs messages safely."""

    def send(
        self,
        *,
        phone: str,
        message: str,
        template_id: str | None = None,
    ) -> ProviderDeliveryResult:
        msg_id = f"mock-wa-{uuid4().hex[:10]}"
        logger.info(
            "Mock SPR WhatsApp [%s] template=%s to=%s: %s",
            msg_id,
            template_id or "text",
            phone,
            message[:140],
        )
        return ProviderDeliveryResult(
            success=True,
            provider_name="mock_spr_whatsapp",
            provider_message_id=msg_id,
        )


class MockSmsProvider:
    """Local dev SMS provider that logs messages safely."""

    def send(
        self,
        *,
        phone: str,
        message: str,
        template_id: str | None = None,
    ) -> ProviderDeliveryResult:
        msg_id = f"mock-sms-{uuid4().hex[:10]}"
        logger.info(
            "Mock SPR SMS [%s] sender=%s dlt=%s to=%s: %s",
            msg_id,
            settings.SPR_SMS_SENDER_ID,
            template_id or "none",
            phone,
            message[:140],
        )
        return ProviderDeliveryResult(
            success=True,
            provider_name="mock_sms",
            provider_message_id=msg_id,
        )


class WebhookWhatsAppProvider:
    """Configurable HTTP webhook provider for Meta WhatsApp Cloud API / BSPs."""

    def send(
        self,
        *,
        phone: str,
        message: str,
        template_id: str | None = None,
    ) -> ProviderDeliveryResult:
        if not settings.SPR_WHATSAPP_API_URL or not settings.SPR_WHATSAPP_API_TOKEN:
            return ProviderDeliveryResult(
                success=False,
                provider_name="spr_whatsapp_gateway",
                error_message="SPR WhatsApp API credentials not configured.",
            )
        payload = json.dumps(
            {
                "messaging_product": "whatsapp",
                "to": phone,
                "type": "text",
                "text": {"body": message},
                "template_name": template_id,
                "phone_number_id": settings.SPR_WHATSAPP_PHONE_NUMBER_ID,
            }
        ).encode("utf-8")
        req = Request(
            settings.SPR_WHATSAPP_API_URL,
            data=payload,
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {settings.SPR_WHATSAPP_API_TOKEN}",
            },
            method="POST",
        )
        try:
            with urlopen(req, timeout=5) as resp:
                if 200 <= resp.status < 300:
                    return ProviderDeliveryResult(
                        success=True,
                        provider_name="spr_whatsapp_gateway",
                        provider_message_id=f"wa-{uuid4().hex[:12]}",
                    )
                return ProviderDeliveryResult(
                    success=False,
                    provider_name="spr_whatsapp_gateway",
                    error_message=f"WhatsApp gateway HTTP {resp.status}",
                )
        except (URLError, TimeoutError, OSError) as exc:
            return ProviderDeliveryResult(
                success=False,
                provider_name="spr_whatsapp_gateway",
                error_message=str(exc)[:240],
            )


class WebhookSmsProvider:
    """Configurable HTTP webhook provider for DLT SMS gateways (MSG91 / Gupshup)."""

    def send(
        self,
        *,
        phone: str,
        message: str,
        template_id: str | None = None,
    ) -> ProviderDeliveryResult:
        if not settings.SPR_SMS_API_URL or not settings.SPR_SMS_API_KEY:
            return ProviderDeliveryResult(
                success=False,
                provider_name="spr_sms_gateway",
                error_message="SPR SMS gateway credentials not configured.",
            )
        payload = json.dumps(
            {
                "sender": settings.SPR_SMS_SENDER_ID,
                "to": phone,
                "message": message,
                "dlt_template_id": template_id,
            }
        ).encode("utf-8")
        req = Request(
            settings.SPR_SMS_API_URL,
            data=payload,
            headers={
                "Content-Type": "application/json",
                "authkey": settings.SPR_SMS_API_KEY,
            },
            method="POST",
        )
        try:
            with urlopen(req, timeout=5) as resp:
                if 200 <= resp.status < 300:
                    return ProviderDeliveryResult(
                        success=True,
                        provider_name="spr_sms_gateway",
                        provider_message_id=f"sms-{uuid4().hex[:12]}",
                    )
                return ProviderDeliveryResult(
                    success=False,
                    provider_name="spr_sms_gateway",
                    error_message=f"SMS gateway HTTP {resp.status}",
                )
        except (URLError, TimeoutError, OSError) as exc:
            return ProviderDeliveryResult(
                success=False,
                provider_name="spr_sms_gateway",
                error_message=str(exc)[:240],
            )


def get_default_providers() -> tuple[NotificationGatewayProvider, NotificationGatewayProvider]:
    """Return active WhatsApp and SMS providers based on `NOTIFICATION_PROVIDER`."""
    if settings.NOTIFICATION_PROVIDER.lower() == "mock":
        return MockWhatsAppProvider(), MockSmsProvider()
    return WebhookWhatsAppProvider(), WebhookSmsProvider()
