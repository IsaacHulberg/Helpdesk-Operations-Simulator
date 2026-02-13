from __future__ import annotations

from uuid import uuid4

from helpdesk_app.models import Priority, TicketStatus


def generate_ticket_number(prefix: str = "TMP") -> str:
    """
    Generate a temporary unique ticket number without a DB roundtrip.

    Ticket numbers are now assigned from the DB autoincrement id (see
    `format_ticket_number()`), but the DB column is NOT NULL so we need a
    placeholder value before INSERT.
    """
    return f"{prefix}-{uuid4().hex[:8].upper()}"


def format_ticket_number(ticket_id: int, width: int = 4) -> str:
    """
    Format the user-facing ticket number as a zero-padded code, e.g. 0001.

    Uses the DB autoincrement `Ticket.id` so numbers are sequential.
    """
    return str(int(ticket_id)).zfill(width)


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

