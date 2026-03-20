from typing import Any, List, Optional

from pydantic import BaseModel, Field


class TaskSubmitRequest(BaseModel):
    """Generic task request payload if you submit JSON-only tasks."""

    params: dict[str, Any] = Field(default_factory=dict)
    model_name: Optional[str] = None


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
    items: List[ProcessorItem]


class TaskStatus(BaseModel):
    task_id: str
    status: str
    progress: float
    result_url: Optional[str] = None
    error: Optional[str] = None
    total_rows: int = 0
    processed_rows: int = 0


class TaskProgressMessage(BaseModel):
    type: str
    task_id: str
    status: str
    progress: float
    total_rows: int = 0
    processed_rows: int = 0
    result_url: Optional[str] = None
    error: Optional[str] = None


class ResultItem(BaseModel):
    id: str
    text: str
    is_relevant: bool
    category: str
    confidence: float
    filtered_by: str
    reason: Optional[str] = None


class TaskResults(BaseModel):
    task_id: str
    status: str
    total: int
    items: List[ResultItem]
