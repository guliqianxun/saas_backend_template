"""initial tables (task, task_record, user)

Revision ID: 001
Revises:
Create Date: 2026-03-20 00:00:00.000000
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # ── user ──────────────────────────────────────────────
    op.create_table(
        "user",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("email", sa.String(length=320), nullable=False),
        sa.Column("hashed_password", sa.String(length=1024), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("is_superuser", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("is_verified", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("nickname", sa.String(length=100), nullable=True),
        sa.Column("quota", sa.Integer(), nullable=False, server_default="100000"),
        sa.Column("organization", sa.String(length=200), nullable=True),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_user_email"), "user", ["email"], unique=True)

    # ── task ──────────────────────────────────────────────
    op.create_table(
        "task",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=True),
        sa.Column(
            "status",
            sa.Enum("pending", "processing", "completed", "failed", name="taskstatus"),
            nullable=False,
            server_default="pending",
        ),
        sa.Column("progress", sa.Float(), nullable=False, server_default="0"),
        sa.Column("total_rows", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("processed_rows", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("original_filename", sa.String(), nullable=False, server_default=""),
        sa.Column("file_path", sa.String(), nullable=False, server_default=""),
        sa.Column("result_url", sa.String(), nullable=True),
        sa.Column("error", sa.Text(), nullable=True),
        sa.Column("params", sa.Text(), nullable=False, server_default="{}"),
        sa.Column("model_name", sa.String(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
            onupdate=sa.func.now(),
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_task_user_id"), "task", ["user_id"], unique=False)
    op.create_index(op.f("ix_task_status"), "task", ["status"], unique=False)

    # ── task_record ───────────────────────────────────────
    op.create_table(
        "task_record",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("task_id", sa.Uuid(), nullable=False),
        sa.Column("item_index", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("input_data", sa.Text(), nullable=False, server_default=""),
        sa.Column("output_data", sa.Text(), nullable=True),
        sa.Column("item_status", sa.String(), nullable=False, server_default="pending"),
        sa.Column("meta", sa.Text(), nullable=True),
        sa.ForeignKeyConstraint(["task_id"], ["task.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_task_record_task_id"), "task_record", ["task_id"], unique=False)


def downgrade() -> None:
    op.drop_index(op.f("ix_task_record_task_id"), table_name="task_record")
    op.drop_table("task_record")

    op.drop_index(op.f("ix_task_status"), table_name="task")
    op.drop_index(op.f("ix_task_user_id"), table_name="task")
    op.drop_table("task")

    op.drop_index(op.f("ix_user_email"), table_name="user")
    op.drop_table("user")

    sa.Enum(name="taskstatus").drop(op.get_bind(), checkfirst=True)
