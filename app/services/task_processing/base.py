from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any, Mapping, Optional


@dataclass(frozen=True)
class TaskProcessorDefinition:
    key: str
    name: str
    description: str
    adapter_key: str = "excel"


@dataclass(frozen=True)
class TaskProcessingContext:
    task_id: str
    user_id: Optional[str]
    target_column: str
    output_column: str
    model_name: Optional[str]
    params: dict[str, Any]


@dataclass(frozen=True)
class TaskRowInput:
    item_index: int
    text: str
    row: Mapping[str, Any]


@dataclass(frozen=True)
class TaskRowResult:
    output_value: Any
    category: str = "processed"
    confidence: float = 1.0
    reason: Optional[str] = None
    item_status: str = "processed"
    meta: Optional[dict[str, Any]] = None

    def to_payload(self, *, processor_key: str) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "processor_key": processor_key,
            "category": self.category,
            "confidence": self.confidence,
            "reason": self.reason,
            "output_value": self.output_value,
        }
        if self.meta is not None:
            payload["meta"] = self.meta
        return payload


class TaskProcessingStrategy(ABC):
    definition: TaskProcessorDefinition

    def validate_params(self, params: dict[str, Any]) -> None:
        return None

    @abstractmethod
    async def process_row(
        self,
        row: TaskRowInput,
        context: TaskProcessingContext,
    ) -> TaskRowResult:
        raise NotImplementedError
