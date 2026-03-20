"""
Repository layer — CRUD operations for Task and TaskRecord.
All query functions accept an optional user_id for multi-tenant isolation.
"""

import uuid
from typing import Optional, List

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Task, TaskStatus, TaskRecord


# ── Task CRUD ──────────────────────────────────────────────

async def create_task(session: AsyncSession, **kwargs) -> Task:
    task = Task(**kwargs)
    session.add(task)
    await session.commit()
    await session.refresh(task)
    return task


async def get_task(
    session: AsyncSession,
    task_id: uuid.UUID,
    user_id: Optional[uuid.UUID] = None,
) -> Optional[Task]:
    """Get a task by ID, optionally scoped to a user."""
    stmt = select(Task).where(Task.id == task_id)
    if user_id is not None:
        stmt = stmt.where(Task.user_id == user_id)
    result = await session.execute(stmt)
    return result.scalar_one_or_none()


async def list_tasks(
    session: AsyncSession,
    user_id: uuid.UUID,
    limit: int = 50,
    offset: int = 0,
) -> List[Task]:
    """List tasks for a specific user (tenant isolation enforced)."""
    stmt = (
        select(Task)
        .where(Task.user_id == user_id)
        .order_by(Task.created_at.desc())
        .offset(offset)
        .limit(limit)
    )
    result = await session.execute(stmt)
    return list(result.scalars().all())


async def update_task(session: AsyncSession, task: Task, **kwargs) -> Task:
    for key, value in kwargs.items():
        setattr(task, key, value)
    session.add(task)
    await session.commit()
    await session.refresh(task)
    return task


# ── TaskRecord CRUD ────────────────────────────────────────

async def bulk_create_records(session: AsyncSession, records: List[TaskRecord]):
    session.add_all(records)
    await session.commit()


async def get_records_by_task(
    session: AsyncSession,
    task_id: uuid.UUID,
    user_id: Optional[uuid.UUID] = None,
) -> List[TaskRecord]:
    stmt = select(TaskRecord).where(TaskRecord.task_id == task_id)
    if user_id is not None:
        stmt = stmt.join(Task, Task.id == TaskRecord.task_id).where(Task.user_id == user_id)
    stmt = stmt.order_by(TaskRecord.item_index)
    result = await session.execute(stmt)
    return list(result.scalars().all())
