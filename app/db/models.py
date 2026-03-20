"""
SQLModel table definitions — generic Task + TaskRecord persistence layer.

Task       — one background processing job (user-scoped, multi-tenant)
TaskRecord — one item within a Task (e.g. one row processed by a pipeline)

Business-specific params are stored as JSON strings in `Task.params`
and `TaskRecord.output_data` so the schema stays domain-agnostic.
"""

import uuid
import enum
from datetime import datetime, timezone
from typing import Optional

from sqlmodel import SQLModel, Field, Column
from sqlalchemy import Text
import sqlalchemy as sa


class TaskStatus(str, enum.Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class Task(SQLModel, table=True):
    """Generic background task — the unit of work for any business pipeline."""

    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    user_id: Optional[uuid.UUID] = Field(default=None, index=True)

    status: TaskStatus = Field(default=TaskStatus.PENDING, index=True)
    progress: float = Field(default=0.0)
    total_rows: int = Field(default=0)
    processed_rows: int = Field(default=0)

    original_filename: str = Field(default="")
    file_path: str = Field(default="")
    result_url: Optional[str] = Field(default=None)
    error: Optional[str] = Field(default=None, sa_column=Column(Text))

    # Business-specific parameters stored as a JSON string.
    # Replace this with concrete columns when your schema is stable.
    params: str = Field(default="{}", sa_column=Column(Text))

    # Optional: which model/channel handled this task (for billing).
    model_name: Optional[str] = Field(default=None)

    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        sa_column=Column(sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    updated_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        sa_column=Column(
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            onupdate=sa.func.now(),
        ),
    )


class TaskRecord(SQLModel, table=True):
    """One processed item within a Task.

    Store raw input and structured output as JSON strings for flexibility.
    Add typed columns here once your domain schema is stable.
    """

    __tablename__ = "task_record"

    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    task_id: uuid.UUID = Field(index=True, foreign_key="task.id")

    item_index: int = Field(default=0)
    input_data: str = Field(default="", sa_column=Column(Text))   # JSON or plain text
    output_data: Optional[str] = Field(default=None, sa_column=Column(Text))  # JSON result
    item_status: str = Field(default="pending")  # "pending" | "ok" | "error"
    meta: Optional[str] = Field(default=None, sa_column=Column(Text))  # extra JSON metadata
