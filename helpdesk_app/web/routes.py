from __future__ import annotations

import math

from flask import Blueprint, flash, redirect, render_template, request, session, url_for
from sqlalchemy import asc, case, desc, func, or_, select

from helpdesk_app.extensions import db
from helpdesk_app.models import Agent, Asset, Priority, Ticket, TicketStatus, User
from helpdesk_app.tickets import format_ticket_number, generate_ticket_number, parse_priority, parse_status

web_bp = Blueprint("web", __name__)


@web_bp.get("/")
def index():
    return redirect(url_for("web.ticket_list"))


@web_bp.get("/tickets")
def ticket_list():
    # "Acting as" support: let the simulator remember a current agent for "My tickets".
    if "as_agent" in request.args:
        as_agent = (request.args.get("as_agent") or "").strip()
        if as_agent == "__clear__":
            session.pop("agent_username", None)
        elif as_agent:
            session["agent_username"] = as_agent

        params = request.args.to_dict(flat=True)
        params.pop("as_agent", None)
        return redirect(url_for("web.ticket_list", **params))

    q = (request.args.get("q") or "").strip()
    view = (request.args.get("view") or "").strip()

    # Filters
    status_raw = (request.args.get("status") or "").strip()
    priority_raw = (request.args.get("priority") or "").strip()
    category = (request.args.get("category") or "").strip()
    asset_hostname = (request.args.get("asset") or "").strip()
    assignee_username = (request.args.get("assignee") or "").strip()
    unassigned = bool(request.args.get("unassigned"))
    mine = bool(request.args.get("mine"))

    current_agent_username = (session.get("agent_username") or "").strip()

    # Saved views (preset filters)
    if view == "new_unassigned":
        status_raw = TicketStatus.NEW.value
        unassigned = True
        mine = False
        assignee_username = ""
    elif view == "waiting_on_user":
        status_raw = TicketStatus.WAITING.value
    elif view == "high_priority":
        priority_raw = ""
    elif view == "recently_updated":
        pass

    status = parse_status(status_raw) if status_raw else None
    priority = parse_priority(priority_raw) if priority_raw else None

    if mine:
        if not current_agent_username:
            flash('Set "Acting as" to use "My tickets".', "error")
            mine = False
        else:
            assignee_username = current_agent_username

    # Sorting
    sort_key = (request.args.get("sort") or "updated").strip().lower()
    sort_dir = (request.args.get("dir") or "desc").strip().lower()
    if sort_dir not in {"asc", "desc"}:
        sort_dir = "desc"
    if sort_key not in {"updated", "priority", "status", "id"}:
        sort_key = "updated"

    # Pagination
    try:
        per_page = int(request.args.get("per_page", 50))
    except Exception:
        per_page = 50
    per_page = max(10, min(per_page, 200))

    try:
        page = int(request.args.get("page", 1))
    except Exception:
        page = 1
    page = max(page, 1)

    # Build base query with joins so search can include requester/asset/assignee.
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

    if view == "high_priority":
        filters.append(Ticket.priority.in_([Priority.P1, Priority.P2]))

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

    base_from = (
        select(Ticket)
        .join(User, Ticket.requester_id == User.id)
        .outerjoin(Asset, Ticket.asset_id == Asset.id)
        .outerjoin(Agent, Ticket.assignee_id == Agent.id)
        .where(*filters)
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
        params = request.args.to_dict(flat=True)
        params["page"] = str(total_pages)
        return redirect(url_for("web.ticket_list", **params))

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
    stmt = base_from.order_by(*order_by).limit(per_page).offset(offset)
    tickets = db.session.execute(stmt).unique().scalars().all()

    # Dropdown options (kept small; good for typical simulator scale).
    categories = (
        db.session.execute(select(func.distinct(Ticket.category)).order_by(Ticket.category).limit(200)).scalars().all()
    )
    assets = (
        db.session.execute(
            select(func.distinct(Asset.hostname))
            .where(Asset.hostname.isnot(None))
            .order_by(Asset.hostname)
            .limit(200)
        )
        .scalars()
        .all()
    )
    agents = (
        db.session.execute(select(Agent.username, Agent.display_name).order_by(Agent.display_name).limit(200))
        .all()
    )

    def _compact(params: dict) -> dict:
        return {k: v for k, v in params.items() if v not in (None, "", False)}

    base_params = {
        "q": q or None,
        "view": view or None,
        "status": status_raw or None,
        "priority": priority_raw or None,
        "category": category or None,
        "asset": asset_hostname or None,
        "assignee": assignee_username or None,
        "unassigned": "1" if unassigned else None,
        "mine": "1" if mine else None,
        "sort": sort_key if sort_key != "updated" else None,
        "dir": sort_dir if (sort_key != "updated" or sort_dir != "desc") else None,
        "per_page": str(per_page) if per_page != 50 else None,
        "page": str(page) if page != 1 else None,
    }

    def _url_with(**overrides) -> str:
        params = dict(base_params)
        params.update(overrides)
        return url_for("web.ticket_list", **_compact(params))

    def _sort_url(col: str) -> str:
        default_dir = "desc" if col == "updated" else "asc"
        if sort_key == col:
            new_dir = "asc" if sort_dir == "desc" else "desc"
        else:
            new_dir = default_dir
        return _url_with(sort=col if col != "updated" else None, dir=new_dir if (col != "updated" or new_dir != "desc") else None, page=None)

    view_urls = {
        "new_unassigned": url_for("web.ticket_list", view="new_unassigned"),
        "waiting_on_user": url_for("web.ticket_list", view="waiting_on_user"),
        "high_priority": url_for("web.ticket_list", view="high_priority"),
        "recently_updated": url_for("web.ticket_list", view="recently_updated"),
    }

    return render_template(
        "tickets/list.html",
        tickets=tickets,
        q=q,
        view=view,
        current_agent_username=current_agent_username,
        statuses=[s.value for s in TicketStatus],
        priorities=[p.value for p in Priority],
        categories=categories,
        assets=assets,
        agents=agents,
        selected_status=status_raw,
        selected_priority=priority_raw,
        selected_category=category,
        selected_asset=asset_hostname,
        selected_assignee=assignee_username,
        mine=mine,
        unassigned=unassigned,
        sort_key=sort_key,
        sort_dir=sort_dir,
        sort_urls={
            "id": _sort_url("id"),
            "updated": _sort_url("updated"),
            "priority": _sort_url("priority"),
            "status": _sort_url("status"),
        },
        total=total,
        page=page,
        per_page=per_page,
        total_pages=total_pages,
        prev_url=_url_with(page=str(page - 1)) if page > 1 else None,
        next_url=_url_with(page=str(page + 1)) if page < total_pages else None,
        first_url=_url_with(page=None),
        last_url=_url_with(page=str(total_pages)) if total_pages > 1 else None,
        clear_url=url_for("web.ticket_list"),
        view_urls=view_urls,
    )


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
    db.session.flush()  # assign autoincrement id for sequential ticket_number
    t.ticket_number = format_ticket_number(t.id)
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


@web_bp.post("/tickets/<int:ticket_id>/delete")
def ticket_delete(ticket_id: int):
    t = db.session.get(Ticket, ticket_id)
    if not t:
        flash(f"Ticket {ticket_id} not found.", "error")
        return redirect(url_for("web.ticket_list"))

    ticket_number = t.ticket_number
    db.session.delete(t)
    db.session.commit()

    flash(f"Deleted ticket {ticket_number}.", "success")
    return redirect(url_for("web.ticket_list"))

