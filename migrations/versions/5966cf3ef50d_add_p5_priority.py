"""add_p5_priority

Revision ID: 5966cf3ef50d
Revises: 580f7a7baf0f
Create Date: 2026-02-07 15:46:11.550773

"""
from alembic import op
from alembic.runtime.environment import EnvironmentContext


# revision identifiers, used by Alembic.
revision = '5966cf3ef50d'
down_revision = '580f7a7baf0f'
branch_labels = None
depends_on = None


def upgrade():
    # Postgres ENUM needs ALTER TYPE to add new values.
    # SQLite uses a generic type/constraint and is left as-is (MVP targets Postgres).
    ctx: EnvironmentContext | None = op.get_context()
    if ctx and ctx.dialect.name == "postgresql":
        op.execute("ALTER TYPE ticket_priority ADD VALUE IF NOT EXISTS 'P5';")


def downgrade():
    # Postgres does not support removing ENUM values easily; no-op.
    return None
