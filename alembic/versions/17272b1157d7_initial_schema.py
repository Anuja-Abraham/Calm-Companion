"""initial_schema — composite index on journal_entries (idempotent for SQLite).

Revision ID: 17272b1157d7
Revises:
Create Date: 2026-04-13 22:35:07.189738

"""

from typing import Sequence, Union

from alembic import op
from sqlalchemy import inspect

revision: str = "17272b1157d7"
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

_INDEX = "ix_journal_entries_user_created_at"


def upgrade() -> None:
    bind = op.get_bind()
    insp = inspect(bind)
    if "journal_entries" not in insp.get_table_names():
        return
    names = {i.get("name") for i in insp.get_indexes("journal_entries")}
    if _INDEX in names:
        return
    op.create_index(_INDEX, "journal_entries", ["user_id", "created_at"], unique=False)


def downgrade() -> None:
    bind = op.get_bind()
    insp = inspect(bind)
    if "journal_entries" not in insp.get_table_names():
        return
    names = {i.get("name") for i in insp.get_indexes("journal_entries")}
    if _INDEX not in names:
        return
    op.drop_index(_INDEX, table_name="journal_entries")
