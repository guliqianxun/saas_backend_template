from typing import Any

from pydantic import BaseModel, Field


class TaskSubmitRequest(BaseModel):
    """Generic task request payload if you submit JSON-only tasks."""

    params: dict[str, Any] = Field(default_factory=dict)
    model_name: str | None = None


class TaskCreateResponse(BaseModel):
    task_id: str
    status: str
    message: str


class ProcessorItem(BaseModel):
    key: str
    name: str
    description: str
    adapter_key: str


class ProcessorListResponse(BaseModel):
    items: list[ProcessorItem]


class TaskStatus(BaseModel):
    task_id: str
    status: str
    progress: float
    result_url: str | None = None
    error: str | None = None
    total_rows: int = 0
    processed_rows: int = 0


class TaskProgressMessage(BaseModel):
    type: str
    task_id: str
    status: str
    progress: float
    total_rows: int = 0
    processed_rows: int = 0
    result_url: str | None = None
    error: str | None = None


class ResultItem(BaseModel):
    id: str
    text: str
    is_relevant: bool
    category: str
    confidence: float
    filtered_by: str
    reason: str | None = None


class TaskResults(BaseModel):
    task_id: str
    status: str
    total: int
    items: list[ResultItem]
