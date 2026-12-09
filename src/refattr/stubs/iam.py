"""S2-IAM stub: identity, role and data scope.

Integration point: replace with the real S2-IAM client. The engine only needs
`authorize(principal_token, org_id, site_id, role, partner_id)` returning a Principal
or raising UnauthorizedError, plus `mask_principal` for audit rows.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from ..errors import UnauthorizedError

ROLES = ("sales", "partner_ops", "finance", "partner", "admin")


@dataclass(frozen=True)
class Principal:
    user_id: str
    role: str
    org_id: str
    site_id: str
    partner_id: Optional[str] = None


class IamStub:
    """Deterministic stand-in: token 'tok|<user>|<role>|<org>|<site>|<partner>'."""

    def __init__(self) -> None:
        self.calls: list[tuple[str, str, str]] = []

    def issue(self, user_id: str, role: str, org_id: str, site_id: str, partner_id: str = "") -> str:
        if role not in ROLES:
            raise ValueError(f"unknown role {role}")
        return f"tok|{user_id}|{role}|{org_id}|{site_id}|{partner_id}"

    def authorize(self, token: str, org_id: str, site_id: str, role: str,
                  partner_id: Optional[str] = None) -> Principal:
        self.calls.append((token, org_id, role))
        parts = (token or "").split("|")
        if len(parts) != 6 or parts[0] != "tok":
            raise UnauthorizedError("anonymous or malformed principal")
        _, user_id, got_role, got_org, got_site, got_partner = parts
        if got_org != org_id or got_site != site_id:
            raise UnauthorizedError("cross-org or cross-site access denied")
        if got_role != role and got_role != "admin":
            raise UnauthorizedError(f"role {got_role} cannot act as {role}")
        if role == "partner" and got_partner != partner_id:
            raise UnauthorizedError("partner scope mismatch")
        return Principal(user_id, got_role, got_org, got_site, got_partner or None)
