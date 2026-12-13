"""Shared authorization checks.

Authorization is decided by Discord permissions and configured role IDs only,
never by role names: anyone with Manage Roles can create or rename a role to
"Staff", but cannot forge a role ID.
"""

from __future__ import annotations

import logging
import os
from typing import Iterable

logger = logging.getLogger(__name__)


def _parse_id(raw: str | None) -> int:
    try:
        return int((raw or "").strip() or 0)
    except ValueError:
        logger.warning("Ignoring non-numeric role ID setting %r", raw)
        return 0


def parse_role_ids(raw: str | None) -> frozenset[int]:
    """Parse a comma/space separated list of role IDs, ignoring bad entries."""
    ids = set()
    for part in (raw or "").replace(",", " ").split():
        value = _parse_id(part)
        if value:
            ids.add(value)
    return frozenset(ids)


def staff_role_id() -> int:
    return _parse_id(os.getenv("STAFF_ROLE_ID"))


def operator_role_ids() -> frozenset[int]:
    """Extra roles (e.g. S6 Professional) allowed to run operator commands."""
    return parse_role_ids(os.getenv("BOT_OPERATOR_ROLE_IDS"))


def _role_ids(member) -> set[int]:
    return {getattr(role, "id", None) for role in (getattr(member, "roles", None) or [])}


def has_any_role_id(member, role_ids: Iterable[int]) -> bool:
    wanted = {rid for rid in role_ids if rid}
    return bool(wanted & _role_ids(member))


def is_admin(member) -> bool:
    perms = getattr(member, "guild_permissions", None)
    return bool(perms is not None and (perms.administrator or perms.manage_guild))


def is_staff(member) -> bool:
    """Administrator / Manage Server, or the configured STAFF_ROLE_ID."""
    if is_admin(member):
        return True
    return has_any_role_id(member, [staff_role_id()])


def is_operator(member) -> bool:
    """Staff, or a role listed in BOT_OPERATOR_ROLE_IDS."""
    return is_staff(member) or has_any_role_id(member, operator_role_ids())
