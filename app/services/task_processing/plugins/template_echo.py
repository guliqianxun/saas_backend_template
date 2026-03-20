from __future__ import annotations

from app.services.task_processing.base import (
    TaskProcessingContext,
    TaskProcessingStrategy,
    TaskProcessorDefinition,
    TaskRowInput,
    TaskRowResult,
)


class TemplateEchoStrategy(TaskProcessingStrategy):
    definition = TaskProcessorDefinition(
        key="template_echo",
        name="Template Echo",
        description="默认占位处理器：逐行标记为 processed，适合作为最小模板。",
        adapter_key="excel",
    )

    async def process_row(
        self,
        row: TaskRowInput,
        context: TaskProcessingContext,
    ) -> TaskRowResult:
        return TaskRowResult(
            output_value="processed",
            category="processed",
            confidence=1.0,
            reason="Processed by template strategy",
            item_status="processed",
            meta={"target_column": context.target_column},
        )
