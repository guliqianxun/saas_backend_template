import asyncio
import json
import logging
import os
import uuid
from typing import Any, List, Optional

from app.auth.users import User
from app.core.config import settings
from app.db import repository as repo
from app.db.engine import async_session
from app.db.models import TaskRecord, TaskStatus as DbTaskStatus
from app.schemas.task import ProcessorItem, ResultItem, TaskStatus
from app.services.task_processing.base import TaskProcessingContext, TaskRowInput
from app.services.task_processing.registry import processor_registry

logger = logging.getLogger(__name__)


class TaskService:
    """Task orchestration service backed by pluggable strategy + adapter handlers."""

    def __init__(self):
        os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
        os.makedirs(settings.OUTPUT_DIR, exist_ok=True)

    def list_processors(self) -> list[ProcessorItem]:
        return [
            ProcessorItem(
                key=definition.key,
                name=definition.name,
                description=definition.description,
                adapter_key=definition.adapter_key,
            )
            for definition in processor_registry.list_strategies()
        ]

    def validate_submission(
        self,
        *,
        processor_key: str,
        params: dict[str, Any],
        filename: str,
    ) -> None:
        strategy = processor_registry.create_strategy(processor_key)
        adapter = processor_registry.get_adapter(strategy.definition.adapter_key)
        if not adapter.supports_filename(filename):
            raise ValueError(
                f"Processor '{processor_key}' only supports files: {adapter.supported_extensions_label()}"
            )
        strategy.validate_params(params)

    async def create_task(
        self,
        file_content: bytes,
        filename: str,
        target_column: str,
        output_column: str,
        model_name: Optional[str],
        processor_key: str,
        params: dict[str, Any],
        user_id: Optional[uuid.UUID] = None,
    ) -> str:
        task_id = uuid.uuid4()
        normalized_processor_key = processor_key.strip() or "template_echo"
        self.validate_submission(
            processor_key=normalized_processor_key,
            params=params,
            filename=filename,
        )

        file_path = os.path.join(settings.UPLOAD_DIR, f"{task_id}_{filename}")
        with open(file_path, "wb") as f:
            f.write(file_content)

        params_payload = {
            "target_column": target_column,
            "output_column": output_column,
            "processor_key": normalized_processor_key,
            "extra": params,
        }

        async with async_session() as session:
            task = await repo.create_task(
                session,
                id=task_id,
                user_id=user_id,
                file_path=file_path,
                original_filename=filename,
                params=json.dumps(params_payload, ensure_ascii=False),
                model_name=model_name,
            )

        return str(task.id)

    async def _mark_failed(self, session, task, message: str) -> None:
        await repo.update_task(
            session,
            task,
            status=DbTaskStatus.FAILED,
            error=message,
        )

    async def process_task(self, task_id: str):
        task_uuid = uuid.UUID(task_id)

        async with async_session() as session:
            task = await repo.get_task(session, task_uuid)
            if not task:
                return

            try:
                await repo.update_task(session, task, status=DbTaskStatus.PROCESSING)

                params = json.loads(task.params or "{}")
                target_col = params.get("target_column", "text")
                output_col = params.get("output_column", "processed_result")
                processor_key = params.get("processor_key", "template_echo")
                extra_params = params.get("extra") if isinstance(params.get("extra"), dict) else {}

                try:
                    strategy = processor_registry.create_strategy(processor_key)
                    strategy.validate_params(extra_params)
                    adapter = processor_registry.get_adapter(strategy.definition.adapter_key)
                except ValueError as exc:
                    await self._mark_failed(session, task, str(exc))
                    return

                try:
                    dataframe = adapter.read_input(task.file_path)
                except Exception as exc:
                    await self._mark_failed(session, task, f"Failed to read input file: {exc}")
                    return

                try:
                    adapter.ensure_target_column(dataframe, target_col)
                except ValueError as exc:
                    await self._mark_failed(session, task, str(exc))
                    return

                total_rows = len(dataframe)
                await repo.update_task(session, task, total_rows=total_rows)

                context = TaskProcessingContext(
                    task_id=task_id,
                    user_id=str(task.user_id) if task.user_id is not None else None,
                    target_column=target_col,
                    output_column=output_col,
                    model_name=task.model_name,
                    params=extra_params,
                )

                batch_size = 50
                output_values: list[Any] = []
                records_to_insert: list[TaskRecord] = []

                for batch_start in range(0, total_rows, batch_size):
                    batch_end = min(batch_start + batch_size, total_rows)

                    for idx in range(batch_start, batch_end):
                        row = dataframe.iloc[idx]
                        text = str(row[target_col])
                        result = await strategy.process_row(
                            TaskRowInput(
                                item_index=idx,
                                text=text,
                                row=row.to_dict(),
                            ),
                            context,
                        )

                        records_to_insert.append(
                            TaskRecord(
                                task_id=task_uuid,
                                item_index=idx,
                                input_data=text,
                                output_data=json.dumps(
                                    result.to_payload(processor_key=processor_key),
                                    ensure_ascii=False,
                                ),
                                item_status=result.item_status,
                                meta=json.dumps(result.meta, ensure_ascii=False)
                                if result.meta is not None
                                else None,
                            )
                        )
                        output_values.append(result.output_value)

                    await repo.bulk_create_records(session, records_to_insert)
                    records_to_insert.clear()

                    progress = (batch_end / total_rows * 100) if total_rows > 0 else 100.0
                    await repo.update_task(
                        session,
                        task,
                        processed_rows=batch_end,
                        progress=progress,
                    )
                    await asyncio.sleep(0)

                output_filename = adapter.write_output(
                    dataframe,
                    output_column=output_col,
                    output_values=output_values,
                    task_id=task_id,
                    original_filename=task.original_filename,
                    output_dir=settings.OUTPUT_DIR,
                )

                await repo.update_task(
                    session,
                    task,
                    status=DbTaskStatus.COMPLETED,
                    result_url=f"/api/v1/download/{output_filename}",
                    progress=100.0,
                )

                if task.user_id is not None:
                    user = await session.get(User, task.user_id)
                    if user is not None:
                        estimated_tokens = total_rows * max(1, settings.TOKENS_PER_ITEM)
                        user.quota = max(user.quota - estimated_tokens, 0)
                        session.add(user)
                        await session.commit()

                logger.info(
                    "Task %s completed with processor=%s: %s rows, output=%s",
                    task_id,
                    processor_key,
                    total_rows,
                    output_filename,
                )

            except Exception as exc:
                logger.error("Task %s failed: %s", task_id, exc, exc_info=True)
                await self._mark_failed(session, task, str(exc))

    async def get_task_status(
        self, task_id: str, user_id: Optional[uuid.UUID] = None
    ) -> Optional[TaskStatus]:
        async with async_session() as session:
            task = await repo.get_task(session, uuid.UUID(task_id), user_id=user_id)
            if not task:
                return None
            return TaskStatus(
                task_id=task_id,
                status=task.status.value,
                progress=task.progress,
                result_url=task.result_url,
                error=task.error,
                total_rows=task.total_rows,
                processed_rows=task.processed_rows,
            )

    async def get_task_results(
        self, task_id: str, user_id: Optional[uuid.UUID] = None
    ) -> Optional[List[ResultItem]]:
        task_uuid = uuid.UUID(task_id)
        async with async_session() as session:
            task = await repo.get_task(session, task_uuid, user_id=user_id)
            if not task:
                return None

            records = await repo.get_records_by_task(session, task_uuid, user_id=user_id)
            items: List[ResultItem] = []

            for record in records:
                payload = {}
                if record.output_data:
                    try:
                        payload = json.loads(record.output_data)
                    except Exception:
                        payload = {}

                items.append(
                    ResultItem(
                        id=str(record.item_index),
                        text=record.input_data,
                        is_relevant=True,
                        category=payload.get("category", record.item_status),
                        confidence=float(payload.get("confidence", 0.0)),
                        filtered_by=payload.get("processor_key", "template"),
                        reason=payload.get("reason"),
                    )
                )

            return items

    async def list_tasks(
        self,
        user_id: uuid.UUID,
        limit: int = 50,
        offset: int = 0,
    ) -> List[TaskStatus]:
        async with async_session() as session:
            tasks = await repo.list_tasks(session, user_id=user_id, limit=limit, offset=offset)
            return [
                TaskStatus(
                    task_id=str(task.id),
                    status=task.status.value,
                    progress=task.progress,
                    result_url=task.result_url,
                    error=task.error,
                    total_rows=task.total_rows,
                    processed_rows=task.processed_rows,
                )
                for task in tasks
            ]


task_service = TaskService()
