from typing import Any
from fastapi import HTTPException, status

from app.db.models.user import User, UserRole
from app.models.user import RoleCapabilities

ROLE_CAPABILITIES: dict[UserRole, RoleCapabilities] = {
    UserRole.OWNER: RoleCapabilities(
        can_view_sales_pricing=True,
        can_view_profit_margins=True,
        can_manage_users=True,
        can_log_site_progress=True,
        can_modify_verified_site_logs=True,
        can_delete_audit_trails=True,
        can_manage_pos=True,
        can_verify_grn=True,
        can_manage_unit_inventory=True,
        can_manage_collections=True,
    ),
    UserRole.PROJECT_OWNER: RoleCapabilities(
        can_view_sales_pricing=True,
        can_view_profit_margins=True,
        can_manage_users=False,
        can_log_site_progress=True,
        can_modify_verified_site_logs=True,
        can_delete_audit_trails=False,
        can_manage_pos=True,
        can_verify_grn=True,
        can_manage_unit_inventory=True,
        can_manage_collections=True,
    ),
    UserRole.SITE_ENGINEER: RoleCapabilities(
        can_view_sales_pricing=False,
        can_view_profit_margins=False,
        can_manage_users=False,
        can_log_site_progress=True,
        can_modify_verified_site_logs=False,
        can_delete_audit_trails=False,
        can_manage_pos=False,
        can_verify_grn=False,
        can_manage_unit_inventory=False,
        can_manage_collections=False,
    ),
    UserRole.ACCOUNTS_SALES: RoleCapabilities(
        can_view_sales_pricing=True,
        can_view_profit_margins=False,
        can_manage_users=False,
        can_log_site_progress=False,
        can_modify_verified_site_logs=False,
        can_delete_audit_trails=False,
        can_manage_pos=True,
        can_verify_grn=True,
        can_manage_unit_inventory=True,
        can_manage_collections=True,
    ),
}

SITE_ENGINEER_REDACTED_FIELDS = {
    "buyer_sale_price",
    "sale_price",
    "base_rate_per_sqft",
    "total_payable",
    "collected_amount",
    "payment_collections",
    "owner_profit_margin",
    "profit_margin",
}

ACCOUNTS_SALES_REDACTED_FIELDS = {
    "owner_profit_margin",
    "profit_margin",
}


class RBACService:
    """Central RBAC policy evaluation and field-level redaction service."""

    @staticmethod
    def get_capabilities(role: UserRole | str) -> RoleCapabilities:
        parsed_role = UserRole(role)
        return ROLE_CAPABILITIES[parsed_role]

    @staticmethod
    def require_roles(user: User, allowed_roles: tuple[UserRole, ...]) -> None:
        user_role = UserRole(user.role)
        if user_role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Role '{user_role.value}' is not authorized for this action.",
            )

    @staticmethod
    def require_capability(user: User, capability: str) -> None:
        caps = RBACService.get_capabilities(user.role)
        if not getattr(caps, capability, False):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Role '{user.role}' lacks required permission '{capability}'.",
            )

    @staticmethod
    def redact_financial_fields(payload: dict[str, Any], user: User) -> dict[str, Any]:
        """Strip restricted financial fields based on caller role."""
        role = UserRole(user.role)
        if role in {UserRole.OWNER, UserRole.PROJECT_OWNER}:
            return dict(payload)
        blocked = (
            SITE_ENGINEER_REDACTED_FIELDS
            if role == UserRole.SITE_ENGINEER
            else ACCOUNTS_SALES_REDACTED_FIELDS
        )
        return {k: v for k, v in payload.items() if k not in blocked}
