from __future__ import annotations

from flask import Blueprint, flash, redirect, render_template, request, url_for
from sqlalchemy import select

from helpdesk_app.extensions import db
from helpdesk_app.models import Asset, Priority, Ticket, TicketStatus, User
from helpdesk_app.tickets import generate_ticket_number, parse_priority, parse_status

web_bp = Blueprint("web", __name__)


@web_bp.get("/")
def index():
    return redirect(url_for("web.ticket_list"))


@web_bp.get("/tickets")
def ticket_list():
    limit = min(int(request.args.get("limit", 50)), 200)
    stmt = select(Ticket).order_by(Ticket.id.desc()).limit(limit)
    tickets = db.session.execute(stmt).scalars().all()
    return render_template("tickets/list.html", tickets=tickets)


@web_bp.route("/tickets/new", methods=["GET", "POST"])
def ticket_new():
    if request.method == "GET":
        return render_template(
            "tickets/new.html",
            priorities=[p.value for p in Priority],
            statuses=[s.value for s in TicketStatus],
        )

    form = request.form
    title = (form.get("title") or "").strip()
    description = (form.get("description") or "").strip()
    category = (form.get("category") or "").strip() or "General"
    priority = parse_priority(form.get("priority")) or Priority.P3
    status = parse_status(form.get("status")) or TicketStatus.NEW

    requester_username = (form.get("requester_username") or "").strip()
    requester_display_name = (form.get("requester_display_name") or "").strip() or requester_username
    requester_department = (form.get("requester_department") or "").strip() or None
    requester_email = (form.get("requester_email") or "").strip() or None

    asset_hostname = (form.get("asset_hostname") or "").strip()
    asset_type = (form.get("asset_type") or "").strip() or "workstation"
    asset_location = (form.get("asset_location") or "").strip() or None

    if not title or not description or not requester_username:
        flash("Title, description, and requester username are required.", "error")
        return redirect(url_for("web.ticket_new"))

    requester = db.session.execute(select(User).where(User.username == requester_username)).scalar_one_or_none()
    if not requester:
        requester = User(
            username=requester_username,
            display_name=requester_display_name or requester_username,
            department=requester_department,
            email=requester_email,
        )
        db.session.add(requester)

    asset = None
    if asset_hostname:
        asset = db.session.execute(select(Asset).where(Asset.hostname == asset_hostname)).scalar_one_or_none()
        if not asset:
            asset = Asset(hostname=asset_hostname, asset_type=asset_type, location=asset_location)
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

    flash(f"Created ticket {t.ticket_number}.", "success")
    return redirect(url_for("web.ticket_detail", ticket_id=t.id))


@web_bp.route("/tickets/<int:ticket_id>", methods=["GET", "POST"])
def ticket_detail(ticket_id: int):
    t = db.session.get(Ticket, ticket_id)
    if not t:
        return render_template("tickets/not_found.html", ticket_id=ticket_id), 404

    if request.method == "POST":
        form = request.form

        if "status" in form:
            parsed = parse_status(form.get("status"))
            if parsed:
                t.status = parsed
            else:
                flash("Invalid status.", "error")

        if "priority" in form:
            parsed = parse_priority(form.get("priority"))
            if parsed:
                t.priority = parsed
            else:
                flash("Invalid priority.", "error")

        t.resolution_summary = (form.get("resolution_summary") or "").strip() or None
        t.resolution_steps = (form.get("resolution_steps") or "").strip() or None

        db.session.commit()
        flash("Ticket updated.", "success")
        return redirect(url_for("web.ticket_detail", ticket_id=t.id))

    return render_template(
        "tickets/detail.html",
        ticket=t,
        priorities=[p.value for p in Priority],
        statuses=[s.value for s in TicketStatus],
    )

