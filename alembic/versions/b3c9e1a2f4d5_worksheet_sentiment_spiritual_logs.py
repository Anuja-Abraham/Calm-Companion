"""worksheet sentiment columns + spiritual_chat_logs

Revision ID: b3c9e1a2f4d5
Revises: 814ff412d12c
Create Date: 2026-04-13

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy import inspect


revision: str = "b3c9e1a2f4d5"
down_revision: Union[str, Sequence[str], None] = "814ff412d12c"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()
    insp = inspect(bind)
    if "worksheet_submissions" in insp.get_table_names():
        cols = {c["name"] for c in insp.get_columns("worksheet_submissions")}
        if "polarity" not in cols:
            op.add_column("worksheet_submissions", sa.Column("polarity", sa.Float(), nullable=True))
        if "primary_emotion" not in cols:
            op.add_column("worksheet_submissions", sa.Column("primary_emotion", sa.String(length=64), nullable=True))
        if "emotions" not in cols:
            op.add_column("worksheet_submissions", sa.Column("emotions", sa.JSON(), nullable=True))

    op.create_table(
        "spiritual_chat_logs",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("user_id", sa.String(length=36), nullable=True),
        sa.Column("message", sa.Text(), nullable=False),
        sa.Column("theme", sa.String(length=128), nullable=False),
        sa.Column("polarity", sa.Float(), nullable=False),
        sa.Column("primary_emotion", sa.String(length=64), nullable=False),
        sa.Column("emotions", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("(CURRENT_TIMESTAMP)"), nullable=True),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_spiritual_chat_logs_user_id"), "spiritual_chat_logs", ["user_id"], unique=False)
    op.create_index(op.f("ix_spiritual_chat_logs_theme"), "spiritual_chat_logs", ["theme"], unique=False)


def downgrade() -> None:
    op.drop_index(op.f("ix_spiritual_chat_logs_theme"), table_name="spiritual_chat_logs")
    op.drop_index(op.f("ix_spiritual_chat_logs_user_id"), table_name="spiritual_chat_logs")
    op.drop_table("spiritual_chat_logs")
    bind = op.get_bind()
    insp = inspect(bind)
    if "worksheet_submissions" in insp.get_table_names():
        cols = {c["name"] for c in insp.get_columns("worksheet_submissions")}
        if "emotions" in cols:
            op.drop_column("worksheet_submissions", "emotions")
        if "primary_emotion" in cols:
            op.drop_column("worksheet_submissions", "primary_emotion")
        if "polarity" in cols:
            op.drop_column("worksheet_submissions", "polarity")
