from __future__ import annotations

import math
import secrets
from typing import Any

from flask import Blueprint, current_app, request
from sqlalchemy import asc, case, desc, func, or_, select

from helpdesk_app.extensions import db
from helpdesk_app.models import Agent, Asset, Priority, Ticket, TicketStatus, User
from helpdesk_app.tickets import format_ticket_number, generate_ticket_number, parse_priority, parse_status

api_bp = Blueprint("api", __name__)


@api_bp.before_request
def _require_api_key():
    """
    Simple API-key auth for all /api/* routes.

    Client must send: X-API-Key: <API_KEY>
    """
    expected = current_app.config.get("HELPDESK_API_KEY")
    if not expected:
        # Misconfiguration: API is enabled but key not set.
        return {"error": "api_not_configured", "message": "API key not configured"}, 503

    provided = request.headers.get("X-API-Key", "")
    if not secrets.compare_digest(provided, expected):
        return {"error": "unauthorized"}, 401


@api_bp.get("/ping")
def ping():
    return {"status": "ok"}


def _ticket_to_dict(t: Ticket) -> dict[str, Any]:
    return {
        "id": t.id,
        "ticket_number": t.ticket_number,
        "title": t.title,
        "description": t.description,
        "category": t.category,
        "priority": t.priority.value if isinstance(t.priority, Priority) else str(t.priority),
        "status": t.status.value if isinstance(t.status, TicketStatus) else str(t.status),
        "requester": {
            "id": t.requester.id,
            "username": t.requester.username,
            "display_name": t.requester.display_name,
            "department": t.requester.department,
            "email": t.requester.email,
        }
        if t.requester
        else None,
        "asset": {
            "id": t.asset.id,
            "hostname": t.asset.hostname,
            "asset_type": t.asset.asset_type,
            "location": t.asset.location,
        }
        if t.asset
        else None,
        "resolution_summary": t.resolution_summary,
        "resolution_steps": t.resolution_steps,
        "created_at": t.created_at.isoformat() if t.created_at else None,
        "updated_at": t.updated_at.isoformat() if t.updated_at else None,
        "closed_at": t.closed_at.isoformat() if t.closed_at else None,
    }


@api_bp.get("/tickets")
def list_tickets():
    q = (request.args.get("q") or "").strip()

    status_raw = (request.args.get("status") or "").strip()
    priority_raw = (request.args.get("priority") or "").strip()
    category = (request.args.get("category") or "").strip()
    asset_hostname = (request.args.get("asset") or "").strip()
    assignee_username = (request.args.get("assignee") or "").strip()
    unassigned = bool(request.args.get("unassigned"))

    status = parse_status(status_raw) if status_raw else None
    priority = parse_priority(priority_raw) if priority_raw else None

    sort_key = (request.args.get("sort") or "updated").strip().lower()
    sort_dir = (request.args.get("dir") or "desc").strip().lower()
    if sort_dir not in {"asc", "desc"}:
        sort_dir = "desc"
    if sort_key not in {"updated", "priority", "status", "id"}:
        sort_key = "updated"

    # Pagination (backwards compatible with old "limit" param)
    try:
        per_page = int(request.args.get("per_page")) if request.args.get("per_page") else None
    except Exception:
        per_page = None
    if per_page is None:
        try:
            per_page = int(request.args.get("limit", 50))
        except Exception:
            per_page = 50
    per_page = max(1, min(per_page, 200))

    try:
        page = int(request.args.get("page", 1))
    except Exception:
        page = 1
    page = max(page, 1)

    filters = []
    if status:
        filters.append(Ticket.status == status)
    if priority:
        filters.append(Ticket.priority == priority)
    if category:
        filters.append(Ticket.category == category)
    if asset_hostname:
        filters.append(Asset.hostname == asset_hostname)
    if assignee_username:
        filters.append(Agent.username == assignee_username)
    if unassigned:
        filters.append(Ticket.assignee_id.is_(None))

    if q:
        like = f"%{q}%"
        filters.append(
            or_(
                Ticket.ticket_number.ilike(like),
                Ticket.title.ilike(like),
                User.username.ilike(like),
                User.display_name.ilike(like),
                Asset.hostname.ilike(like),
            )
        )

    count_stmt = (
        select(func.count(func.distinct(Ticket.id)))
        .select_from(Ticket)
        .join(User, Ticket.requester_id == User.id)
        .outerjoin(Asset, Ticket.asset_id == Asset.id)
        .outerjoin(Agent, Ticket.assignee_id == Agent.id)
        .where(*filters)
    )
    total = int(db.session.execute(count_stmt).scalar_one())
    total_pages = max(1, math.ceil(total / per_page)) if total else 1
    if page > total_pages:
        page = total_pages

    priority_rank = case(
        (Ticket.priority == Priority.P1, 1),
        (Ticket.priority == Priority.P2, 2),
        (Ticket.priority == Priority.P3, 3),
        (Ticket.priority == Priority.P4, 4),
        (Ticket.priority == Priority.P5, 5),
        else_=99,
    )
    status_rank = case(
        (Ticket.status == TicketStatus.NEW, 1),
        (Ticket.status == TicketStatus.IN_PROGRESS, 2),
        (Ticket.status == TicketStatus.WAITING, 3),
        (Ticket.status == TicketStatus.RESOLVED, 4),
        (Ticket.status == TicketStatus.CLOSED, 5),
        else_=99,
    )

    if sort_key == "updated":
        sort_expr = Ticket.updated_at
    elif sort_key == "priority":
        sort_expr = priority_rank
    elif sort_key == "status":
        sort_expr = status_rank
    else:
        sort_expr = Ticket.id

    order_fn = asc if sort_dir == "asc" else desc
    if sort_key == "updated":
        order_by = [order_fn(sort_expr), Ticket.id.desc()]
    else:
        order_by = [order_fn(sort_expr), Ticket.updated_at.desc(), Ticket.id.desc()]

    offset = (page - 1) * per_page
    stmt = (
        select(Ticket)
        .join(User, Ticket.requester_id == User.id)
        .outerjoin(Asset, Ticket.asset_id == Asset.id)
        .outerjoin(Agent, Ticket.assignee_id == Agent.id)
        .where(*filters)
        .order_by(*order_by)
        .limit(per_page)
        .offset(offset)
    )
    tickets = db.session.execute(stmt).unique().scalars().all()

    return {
        "tickets": [_ticket_to_dict(t) for t in tickets],
        "page": page,
        "per_page": per_page,
        "total": total,
        "total_pages": total_pages,
    }


@api_bp.get("/tickets/<int:ticket_id>")
def get_ticket(ticket_id: int):
    t = db.session.get(Ticket, ticket_id)
    if not t:
        return {"error": "not_found"}, 404
    return _ticket_to_dict(t)


@api_bp.post("/tickets")
def create_ticket():
    data = request.get_json(silent=True) or {}

    title = (data.get("title") or "").strip()
    description = (data.get("description") or "").strip()
    category = (data.get("category") or "").strip() or "General"

    requester_username = (data.get("requester_username") or "").strip()
    requester_display_name = (data.get("requester_display_name") or "").strip() or requester_username
    requester_department = (data.get("requester_department") or "").strip() or None
    requester_email = (data.get("requester_email") or "").strip() or None

    if not title or not description or not requester_username:
        return {
            "error": "validation_error",
            "message": "title, description, and requester_username are required",
        }, 400

    priority = parse_priority(data.get("priority")) or Priority.P3
    status = parse_status(data.get("status")) or TicketStatus.NEW

    # Requester: get-or-create by username
    requester = db.session.execute(select(User).where(User.username == requester_username)).scalar_one_or_none()
    if not requester:
        requester = User(
            username=requester_username,
            display_name=requester_display_name or requester_username,
            department=requester_department,
            email=requester_email,
        )
        db.session.add(requester)

    # Asset: optional (hostname)
    asset = None
    asset_hostname = (data.get("asset_hostname") or "").strip()
    if asset_hostname:
        asset = db.session.execute(select(Asset).where(Asset.hostname == asset_hostname)).scalar_one_or_none()
        if not asset:
            asset = Asset(
                hostname=asset_hostname,
                asset_type=(data.get("asset_type") or "").strip() or "workstation",
                location=(data.get("asset_location") or "").strip() or None,
            )
            db.session.add(asset)

    t = Ticket(
        ticket_number=generate_ticket_number(),
        title=title,
        description=description,
        category=category,
        priority=priority,
        status=status,
        requester=requester,
        asset=asset,
    )
    db.session.add(t)
    db.session.flush()  # assign autoincrement id for sequential ticket_number
    t.ticket_number = format_ticket_number(t.id)
    db.session.commit()
    return _ticket_to_dict(t), 201


@api_bp.patch("/tickets/<int:ticket_id>")
def update_ticket(ticket_id: int):
    t = db.session.get(Ticket, ticket_id)
    if not t:
        return {"error": "not_found"}, 404

    data = request.get_json(silent=True) or {}

    if "title" in data:
        t.title = (data.get("title") or "").strip()
    if "description" in data:
        t.description = (data.get("description") or "").strip()
    if "category" in data:
        t.category = (data.get("category") or "").strip() or t.category

    if "priority" in data:
        parsed = parse_priority(data.get("priority"))
        if not parsed:
            return {"error": "validation_error", "message": "invalid priority"}, 400
        t.priority = parsed

    if "status" in data:
        parsed = parse_status(data.get("status"))
        if not parsed:
            return {"error": "validation_error", "message": "invalid status"}, 400
        t.status = parsed

    if "resolution_summary" in data:
        t.resolution_summary = (data.get("resolution_summary") or "").strip() or None
    if "resolution_steps" in data:
        t.resolution_steps = (data.get("resolution_steps") or "").strip() or None

    db.session.commit()
    return _ticket_to_dict(t)


@api_bp.delete("/tickets/<int:ticket_id>")
def delete_ticket(ticket_id: int):
    t = db.session.get(Ticket, ticket_id)
    if not t:
        return {"error": "not_found"}, 404

    db.session.delete(t)
    db.session.commit()
    return {"status": "deleted", "id": ticket_id}

