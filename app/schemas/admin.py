from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field


class AdminUserItem(BaseModel):
    id: UUID
    email: str
    nickname: str | None = None
    organization: str | None = None
    quota: int
    is_active: bool
    is_superuser: bool
    is_verified: bool


class AdminUserListResponse(BaseModel):
    total: int
    items: list[AdminUserItem]


class AdminUserUpdateRequest(BaseModel):
    nickname: str | None = Field(default=None, max_length=100)
    organization: str | None = Field(default=None, max_length=200)
    quota: int | None = Field(default=None, ge=0)
    is_superuser: bool | None = None
    is_active: bool | None = None


class AdminUserCreateRequest(BaseModel):
    email: str = Field(max_length=320)
    password: str = Field(min_length=6, max_length=128)
    nickname: str | None = Field(default=None, max_length=100)
    organization: str | None = Field(default=None, max_length=200)
    is_superuser: bool = False


class AdminUserRoleFilter(BaseModel):
    role: Literal["all", "admin", "member"] = "all"


class AdminAssetTaskItem(BaseModel):
    task_id: UUID
    user_id: UUID | None = None
    user_email: str | None = None
    status: str
    progress: float
    total_rows: int
    processed_rows: int
    original_filename: str
    result_url: str | None = None
    created_at: datetime
    updated_at: datetime


class AdminAssetTaskListResponse(BaseModel):
    total: int
    items: list[AdminAssetTaskItem]


class AdminAssetTaskDetail(BaseModel):
    task_id: UUID
    user_id: UUID | None = None
    user_email: str | None = None
    status: str
    progress: float
    total_rows: int
    processed_rows: int
    original_filename: str
    file_path: str
    result_url: str | None = None
    error: str | None = None
    sample_results: list[dict]


class AdminFileItem(BaseModel):
    scope: Literal["uploads", "outputs"]
    name: str
    size: int
    modified_at: datetime


class AdminFileListResponse(BaseModel):
    total: int
    items: list[AdminFileItem]


class AdminStorageUsage(BaseModel):
    uploads_bytes: int
    outputs_bytes: int
    total_bytes: int


class AdminOverviewStats(BaseModel):
    total_jobs: int
    total_rows: int
    active_users: int
    today_token_estimate: int


class AdminTrendItem(BaseModel):
    day: str
    jobs: int


class AdminDistributionItem(BaseModel):
    label: str
    count: int


class AdminTopUserItem(BaseModel):
    user_id: UUID
    email: str | None = None
    jobs: int
    rows: int


class AdminDashboardStats(BaseModel):
    overview: AdminOverviewStats
    trend: list[AdminTrendItem]
    pipeline_distribution: list[AdminDistributionItem]
    top_users: list[AdminTopUserItem]


class AdminBillingUserUsageItem(BaseModel):
    user_id: UUID
    email: str | None = None
    quota: int
    estimated_tokens_used: int
    job_count: int


class AdminBillingChannelCostItem(BaseModel):
    model_name: str
    estimated_tokens: int
    estimated_cost: float


class AdminBillingAlertItem(BaseModel):
    user_id: UUID
    email: str | None = None
    quota: int
    threshold: int


class AdminBillingDashboard(BaseModel):
    user_usage: list[AdminBillingUserUsageItem]
    channel_costs: list[AdminBillingChannelCostItem]
    alerts: list[AdminBillingAlertItem]


class MyOverviewStats(BaseModel):
    my_jobs: int
    my_rows: int
    quota: int
    estimated_tokens_used: int
