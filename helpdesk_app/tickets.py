from __future__ import annotations

from uuid import uuid4

from helpdesk_app.models import Priority, TicketStatus


def generate_ticket_number(prefix: str = "INC") -> str:
    """
    Generate a unique-ish ticket number without a DB roundtrip.

    MVP choice: UUID-based for simplicity; can be swapped later for sequences.
    """
    return f"{prefix}-{uuid4().hex[:8].upper()}"


def parse_priority(value) -> Priority | None:
    if value is None:
        return None
    if isinstance(value, Priority):
        return value
    s = str(value).strip().upper()
    try:
        return Priority[s]  # allow "P1" etc
    except KeyError:
        pass
    for p in Priority:
        if p.value.upper() == s:
            return p
    return None


def parse_status(value) -> TicketStatus | None:
    if value is None:
        return None
    if isinstance(value, TicketStatus):
        return value
    s = str(value).strip().lower()

    # Accept enum names
    name_map = {k.lower(): v for k, v in TicketStatus.__members__.items()}
    if s in name_map:
        return name_map[s]

    # Accept enum values
    for st in TicketStatus:
        if st.value.lower() == s:
            return st
    return None

