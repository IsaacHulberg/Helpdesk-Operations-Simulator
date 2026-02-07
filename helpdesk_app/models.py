from __future__ import annotations

from datetime import datetime
from enum import Enum

from sqlalchemy import Index, func

from helpdesk_app.extensions import db


def _enum_values(enum_cls) -> list[str]:
    return [e.value for e in enum_cls]


class Priority(str, Enum):
    P1 = "P1"
    P2 = "P2"
    P3 = "P3"
    P4 = "P4"
    P5 = "P5"


class TicketStatus(str, Enum):
    NEW = "New"
    IN_PROGRESS = "In Progress"
    WAITING = "Waiting"
    RESOLVED = "Resolved"
    CLOSED = "Closed"


class User(db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(255), unique=True, nullable=False)
    display_name = db.Column(db.String(255), nullable=False)
    department = db.Column(db.String(255))
    email = db.Column(db.String(255))

    created_at = db.Column(db.DateTime, nullable=False, server_default=func.now())


class Agent(db.Model):
    __tablename__ = "agents"

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(255), unique=True, nullable=False)
    display_name = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(50), nullable=False, server_default="agent")

    created_at = db.Column(db.DateTime, nullable=False, server_default=func.now())


class Asset(db.Model):
    __tablename__ = "assets"

    id = db.Column(db.Integer, primary_key=True)
    hostname = db.Column(db.String(255), unique=True, nullable=False)
    asset_type = db.Column(db.String(50), nullable=False, server_default="workstation")
    location = db.Column(db.String(255))

    created_at = db.Column(db.DateTime, nullable=False, server_default=func.now())


class Ticket(db.Model):
    __tablename__ = "tickets"

    id = db.Column(db.Integer, primary_key=True)
    ticket_number = db.Column(db.String(50), unique=True, nullable=False)
    title = db.Column(db.String(255), nullable=False)
    description = db.Column(db.Text, nullable=False)
    category = db.Column(db.String(100), nullable=False)
    priority = db.Column(
        db.Enum(Priority, values_callable=_enum_values, name="ticket_priority"),
        nullable=False,
    )
    status = db.Column(
        db.Enum(TicketStatus, values_callable=_enum_values, name="ticket_status"),
        nullable=False,
    )

    requester_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    assignee_id = db.Column(db.Integer, db.ForeignKey("agents.id"))
    asset_id = db.Column(db.Integer, db.ForeignKey("assets.id"))

    resolution_summary = db.Column(db.Text)
    resolution_steps = db.Column(db.Text)

    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)
    closed_at = db.Column(db.DateTime)

    requester = db.relationship("User", lazy="joined")
    assignee = db.relationship("Agent", lazy="joined")
    asset = db.relationship("Asset", lazy="joined")
    comments = db.relationship("Comment", back_populates="ticket", cascade="all, delete-orphan")
    history = db.relationship("TicketHistory", back_populates="ticket", cascade="all, delete-orphan")

    __table_args__ = (
        Index("idx_tickets_status", "status"),
        Index("idx_tickets_priority", "priority"),
    )


class CommentAuthorType(str, Enum):
    USER = "user"
    AGENT = "agent"


class Comment(db.Model):
    __tablename__ = "comments"

    id = db.Column(db.Integer, primary_key=True)
    ticket_id = db.Column(db.Integer, db.ForeignKey("tickets.id"), nullable=False, index=True)

    author_type = db.Column(
        db.Enum(CommentAuthorType, values_callable=_enum_values, name="comment_author_type"),
        nullable=False,
    )
    author_id = db.Column(db.Integer, nullable=False)

    body = db.Column(db.Text, nullable=False)
    is_internal = db.Column(db.Boolean, nullable=False, default=True)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)

    ticket = db.relationship("Ticket", back_populates="comments")


class TicketHistory(db.Model):
    __tablename__ = "ticket_history"

    id = db.Column(db.Integer, primary_key=True)
    ticket_id = db.Column(db.Integer, db.ForeignKey("tickets.id"), nullable=False, index=True)

    field_name = db.Column(db.String(255), nullable=False)
    old_value = db.Column(db.Text)
    new_value = db.Column(db.Text)

    changed_by_agent_id = db.Column(db.Integer, db.ForeignKey("agents.id"))
    changed_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)

    ticket = db.relationship("Ticket", back_populates="history")
    changed_by = db.relationship("Agent", lazy="joined")

