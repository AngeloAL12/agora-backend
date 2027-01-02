"""add ai message reports

Revision ID: a9d4c7e1b520
Revises: c4f9e7a21b63
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "a9d4c7e1b520"
down_revision: str | Sequence[str] | None = "c4f9e7a21b63"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # ADD VALUE no puede usarse dentro de la misma transacción en PostgreSQL.
    with op.get_context().autocommit_block():
        op.execute("ALTER TYPE contenttargettype ADD VALUE IF NOT EXISTS 'AI_MESSAGE'")
    op.alter_column(
        "content_report", "reported_user_id", existing_type=sa.Integer(), nullable=True
    )
    op.alter_column(
        "content_report", "club_id", existing_type=sa.Integer(), nullable=True
    )


def downgrade() -> None:
    # PostgreSQL no permite quitar un valor de un enum; solo se borran sus filas.
    op.execute("DELETE FROM content_report WHERE target_type = 'AI_MESSAGE'")
    op.alter_column(
        "content_report", "club_id", existing_type=sa.Integer(), nullable=False
    )
    op.alter_column(
        "content_report", "reported_user_id", existing_type=sa.Integer(), nullable=False
    )
