from __future__ import annotations

import random
from datetime import datetime

import click
from flask import Flask
from flask.cli import with_appcontext
from sqlalchemy import select

from helpdesk_app.extensions import db
from helpdesk_app.models import Asset, Priority, Ticket, TicketStatus, User
from helpdesk_app.tickets import format_ticket_number, generate_ticket_number


def register_cli(app: Flask) -> None:
    app.cli.add_command(seed)


def _utcnow() -> datetime:
    return datetime.utcnow()


@click.command("seed")
@click.option("--count", default=8, type=int, show_default=True, help="Number of demo tickets to create.")
@with_appcontext
def seed(count: int) -> None:
    """
    Seed the database with a small set of demo users/assets/tickets.
    """
    # Optional reuse of existing template text
    try:
        from scenarios import TICKET_TEMPLATES  # type: ignore
    except Exception:
        TICKET_TEMPLATES = []

    demo_users = [
        ("mchen", "Mike Chen", "Finance", "mchen@lab.local"),
        ("slopez", "Sofia Lopez", "HR", "slopez@lab.local"),
        ("jking", "Jordan King", "Sales", "jking@lab.local"),
    ]
    demo_assets = [
        ("WKS01", "workstation", "HQ"),
        ("WKS02", "workstation", "HQ"),
        ("LTP01", "laptop", "Remote"),
    ]

    users: list[User] = []
    for username, display_name, department, email in demo_users:
        u = db.session.execute(select(User).where(User.username == username)).scalar_one_or_none()
        if not u:
            u = User(username=username, display_name=display_name, department=department, email=email)
            db.session.add(u)
        users.append(u)

    assets: list[Asset] = []
    for hostname, asset_type, location in demo_assets:
        a = db.session.execute(select(Asset).where(Asset.hostname == hostname)).scalar_one_or_none()
        if not a:
            a = Asset(hostname=hostname, asset_type=asset_type, location=location)
            db.session.add(a)
        assets.append(a)

    db.session.flush()  # assign ids to new rows before creating tickets

    created = 0
    for _ in range(max(count, 0)):
        if TICKET_TEMPLATES:
            tmpl = random.choice(TICKET_TEMPLATES)
            title = tmpl.get("title", "Helpdesk issue")
            category = tmpl.get("category", "General")
            description = tmpl.get("notes", "User reported an issue.")
        else:
            title = random.choice(
                [
                    "Password expired - user can't log in",
                    "Can't access department share",
                    "Internal site unreachable",
                    "Mapped drive missing",
                ]
            )
            category = random.choice(["Identity", "Access", "Network", "GPO"])
            description = "Demo ticket seeded for MVP testing."

        t = Ticket(
            ticket_number=generate_ticket_number(),
            title=title,
            description=description,
            category=category,
            priority=random.choice([Priority.P1, Priority.P2, Priority.P3, Priority.P4, Priority.P5]),
            status=TicketStatus.NEW,
            requester=random.choice(users),
            asset=random.choice(assets),
            created_at=_utcnow(),
            updated_at=_utcnow(),
        )
        db.session.add(t)
        db.session.flush()  # assign id for sequential ticket_number
        t.ticket_number = format_ticket_number(t.id)
        created += 1

    db.session.commit()
    click.echo(f"Seeded {created} tickets.")

