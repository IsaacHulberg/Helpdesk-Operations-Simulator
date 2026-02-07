from __future__ import annotations

import secrets
from typing import Any

from flask import Blueprint, current_app, request
from sqlalchemy import select

from helpdesk_app.extensions import db
from helpdesk_app.models import Asset, Priority, Ticket, TicketStatus, User
from helpdesk_app.tickets import generate_ticket_number, parse_priority, parse_status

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
    limit = min(int(request.args.get("limit", 50)), 200)
    stmt = select(Ticket).order_by(Ticket.id.desc()).limit(limit)
    tickets = db.session.execute(stmt).scalars().all()
    return {"tickets": [_ticket_to_dict(t) for t in tickets]}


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

