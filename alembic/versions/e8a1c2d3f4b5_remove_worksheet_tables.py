"""remove worksheet tables

Revision ID: e8a1c2d3f4b5
Revises: b3c9e1a2f4d5
Create Date: 2026-05-02

"""

from typing import Sequence, Union

from alembic import op
from sqlalchemy import inspect

revision: str = "e8a1c2d3f4b5"
down_revision: Union[str, Sequence[str], None] = "b3c9e1a2f4d5"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()
    insp = inspect(bind)
    names = set(insp.get_table_names())
    if "worksheet_submissions" in names:
        op.drop_table("worksheet_submissions")
    if "worksheet_templates" in names:
        op.drop_table("worksheet_templates")


def downgrade() -> None:
    pass
