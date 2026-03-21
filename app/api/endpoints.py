import asyncio
import json
import os
import random
import uuid
from datetime import UTC, datetime, timedelta

import pandas as pd
from fastapi import (
    APIRouter,
    BackgroundTasks,
    Depends,
    File,
    Form,
    HTTPException,
    UploadFile,
    WebSocket,
    WebSocketDisconnect,
)
from fastapi.responses import FileResponse
from sqlalchemy import desc, func
from sqlmodel import select

from app.auth.users import User, current_active_user, current_superuser, get_user_manager
from app.core.config import settings
from app.db.engine import async_session
from app.db.models import Task, TaskRecord
from app.schemas.admin import (
    AdminAssetTaskDetail,
    AdminAssetTaskItem,
    AdminAssetTaskListResponse,
    AdminBillingAlertItem,
    AdminBillingChannelCostItem,
    AdminBillingDashboard,
    AdminBillingUserUsageItem,
    AdminDashboardStats,
    AdminDistributionItem,
    AdminFileItem,
    AdminFileListResponse,
    AdminOverviewStats,
    AdminStorageUsage,
    AdminTopUserItem,
    AdminTrendItem,
    AdminUserCreateRequest,
    AdminUserItem,
    AdminUserListResponse,
    AdminUserUpdateRequest,
    MyOverviewStats,
)
from app.schemas.common import ApiErrorCode, ApiErrorResponse
from app.schemas.task import (
    ProcessorListResponse,
    TaskCreateResponse,
    TaskProgressMessage,
    TaskResults,
    TaskStatus,
)
from app.services.task_service import task_service

router = APIRouter(
    responses={
        400: {"model": ApiErrorResponse, "description": "Bad Request"},
        401: {"model": ApiErrorResponse, "description": "Unauthorized"},
        402: {"model": ApiErrorResponse, "description": "Quota Exhausted"},
        403: {"model": ApiErrorResponse, "description": "Forbidden"},
        404: {"model": ApiErrorResponse, "description": "Not Found"},
    }
)


def _infer_error_code(status_code: int, detail: str) -> ApiErrorCode:
    detail_l = detail.lower()

    if status_code == 402:
        return ApiErrorCode.QUOTA_EXHAUSTED
    if "invalid file scope" in detail_l:
        return ApiErrorCode.INVALID_FILE_SCOPE
    if "only excel files are supported" in detail_l:
        return ApiErrorCode.UNSUPPORTED_FILE_TYPE
    if "failed to read file" in detail_l:
        return ApiErrorCode.FILE_READ_FAILED
    if "column" in detail_l and "not found" in detail_l:
        return ApiErrorCode.COLUMN_NOT_FOUND
    if "task not found" in detail_l:
        return ApiErrorCode.TASK_NOT_FOUND
    if "user not found" in detail_l:
        return ApiErrorCode.USER_NOT_FOUND
    if "file not found" in detail_l:
        return ApiErrorCode.FILE_NOT_FOUND
    if "cannot remove your own admin role" in detail_l:
        return ApiErrorCode.SELF_ROLE_CHANGE_FORBIDDEN
    if "cannot disable your own account" in detail_l:
        return ApiErrorCode.SELF_DISABLE_FORBIDDEN
    if "superuser required" in detail_l:
        return ApiErrorCode.SUPERUSER_REQUIRED

    if status_code == 400:
        return ApiErrorCode.BAD_REQUEST
    if status_code == 401:
        return ApiErrorCode.UNAUTHORIZED
    if status_code == 403:
        return ApiErrorCode.FORBIDDEN
    if status_code == 404:
        return ApiErrorCode.NOT_FOUND
    return ApiErrorCode.UNKNOWN


def _raise_api_error(
    *,
    status_code: int,
    detail: str,
    code: ApiErrorCode | None = None,
) -> None:
    error_code = code or _infer_error_code(status_code, detail)
    raise HTTPException(
        status_code=status_code,
        detail=detail,
        headers={"X-Error-Code": error_code.value},
    )


def _build_progress_message(
    task_id: str, status: TaskStatus, message_type: str
) -> TaskProgressMessage:
    return TaskProgressMessage(
        type=message_type,
        task_id=task_id,
        status=status.status,
        progress=status.progress,
        total_rows=status.total_rows,
        processed_rows=status.processed_rows,
        result_url=status.result_url,
        error=status.error,
    )


def _parse_params_json(params_json: str) -> dict:
    try:
        params = json.loads(params_json or "{}")
        if not isinstance(params, dict):
            return {}
        return params
    except Exception:
        return {}


def _resolve_processor_key(processor_key: str, params: dict) -> str:
    processor_from_params = params.pop("processor_key", None)
    if isinstance(processor_from_params, str) and processor_from_params.strip():
        return processor_from_params.strip()
    normalized = processor_key.strip()
    return normalized or "template_echo"


def _to_admin_user_item(user: User) -> AdminUserItem:
    return AdminUserItem(
        id=user.id,
        email=user.email,
        nickname=user.nickname,
        organization=user.organization,
        quota=user.quota,
        is_active=user.is_active,
        is_superuser=user.is_superuser,
        is_verified=user.is_verified,
    )


def _safe_file_path(scope: str, filename: str) -> str:
    if scope not in {"uploads", "outputs"}:
        _raise_api_error(status_code=400, detail="Invalid file scope")
    root = settings.UPLOAD_DIR if scope == "uploads" else settings.OUTPUT_DIR
    safe_name = os.path.basename(filename)
    return os.path.join(root, safe_name)


def _list_scope_files(scope: str) -> list[AdminFileItem]:
    root = settings.UPLOAD_DIR if scope == "uploads" else settings.OUTPUT_DIR
    os.makedirs(root, exist_ok=True)

    items: list[AdminFileItem] = []
    for entry in os.scandir(root):
        if not entry.is_file():
            continue
        stat = entry.stat()
        items.append(
            AdminFileItem(
                scope=scope,
                name=entry.name,
                size=stat.st_size,
                modified_at=datetime.fromtimestamp(stat.st_mtime, tz=UTC),
            )
        )

    items.sort(key=lambda item: item.modified_at, reverse=True)
    return items


@router.post("/sample")
async def sample_from_file(
    file: UploadFile = File(...),
    target_column: str = Form(...),
    n: int = Form(5),
):
    """Extract N random rows from an uploaded Excel file."""
    if not file.filename.endswith((".xlsx", ".xls")):
        _raise_api_error(status_code=400, detail="Only Excel files are supported")

    content = await file.read()

    try:
        import io

        df = pd.read_excel(io.BytesIO(content))
    except Exception as e:
        _raise_api_error(status_code=400, detail=f"Failed to read file: {e}")

    if target_column not in df.columns:
        _raise_api_error(
            status_code=400,
            detail=f"Column '{target_column}' not found. Available: {list(df.columns)}",
        )

    sample_n = min(n, len(df))
    indices = random.sample(range(len(df)), sample_n)
    texts = [str(df.iloc[i][target_column]) for i in indices]

    return {"texts": texts, "total_rows": len(df)}


@router.post("/tasks/submit", response_model=TaskCreateResponse)
async def submit_task(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    target_column: str = Form(...),
    output_column: str = Form("processed_result"),
    processor_key: str = Form("template_echo"),
    model_name: str | None = Form(None),
    params_json: str = Form("{}"),
    user: User = Depends(current_active_user),
):
    if user.quota <= 0:
        _raise_api_error(
            status_code=402, detail="Quota exhausted. Please recharge your token quota."
        )

    file_content = await file.read()
    params = _parse_params_json(params_json)
    resolved_processor_key = _resolve_processor_key(processor_key, params)

    try:
        task_service.validate_submission(
            processor_key=resolved_processor_key,
            params=params,
            filename=file.filename,
        )
    except ValueError as exc:
        _raise_api_error(status_code=400, detail=str(exc))

    task_id = await task_service.create_task(
        file_content=file_content,
        filename=file.filename,
        target_column=target_column,
        output_column=output_column,
        processor_key=resolved_processor_key,
        model_name=model_name,
        params=params,
        user_id=user.id,
    )

    background_tasks.add_task(task_service.process_task, task_id)

    return TaskCreateResponse(
        task_id=task_id,
        status="pending",
        message="Task created successfully",
    )


@router.get("/processors", response_model=ProcessorListResponse)
async def list_processors(user: User = Depends(current_active_user)):
    _ = user
    return ProcessorListResponse(items=task_service.list_processors())


@router.post("/clean", response_model=TaskCreateResponse)
async def clean_compat_alias(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    prompt_template: str = Form(""),
    target_column: str = Form(...),
    output_column: str = Form("processed_result"),
    processor_key: str = Form("template_echo"),
    model_name: str | None = Form(None),
    user: User = Depends(current_active_user),
):
    """Backward-compatible alias for legacy clients using /clean."""
    return await submit_task(
        background_tasks=background_tasks,
        file=file,
        target_column=target_column,
        output_column=output_column,
        processor_key=processor_key,
        model_name=model_name,
        params_json=json.dumps({"prompt_template": prompt_template}),
        user=user,
    )


@router.get("/status/{task_id}", response_model=TaskStatus)
async def get_status(task_id: str, user: User = Depends(current_active_user)):
    status = await task_service.get_task_status(task_id, user_id=user.id)
    if not status:
        _raise_api_error(status_code=404, detail="Task not found")
    return status


@router.websocket("/ws/progress/{task_id}")
async def websocket_task_progress(websocket: WebSocket, task_id: str):
    """Push task progress snapshots over WebSocket with 1s update cadence."""
    await websocket.accept()

    try:
        initial_status = await task_service.get_task_status(task_id)
        if initial_status is None:
            not_found = TaskProgressMessage(
                type="not_found",
                task_id=task_id,
                status="not_found",
                progress=0,
                error="Task not found",
            )
            await websocket.send_json(not_found.model_dump())
            await websocket.close(code=1008)
            return

        await websocket.send_json(
            _build_progress_message(task_id, initial_status, "connected").model_dump()
        )

        while True:
            status = await task_service.get_task_status(task_id)
            if status is None:
                not_found = TaskProgressMessage(
                    type="not_found",
                    task_id=task_id,
                    status="not_found",
                    progress=0,
                    error="Task not found",
                )
                await websocket.send_json(not_found.model_dump())
                await websocket.close(code=1008)
                return

            message_type = "progress"
            if status.status == "completed":
                message_type = "completed"
            elif status.status == "failed":
                message_type = "failed"

            await websocket.send_json(
                _build_progress_message(task_id, status, message_type).model_dump()
            )

            if message_type in {"completed", "failed"}:
                await websocket.close(code=1000)
                return

            await asyncio.sleep(1)
    except WebSocketDisconnect:
        return


@router.get("/tasks", response_model=list[TaskStatus])
async def list_tasks(
    limit: int = 50,
    offset: int = 0,
    user: User = Depends(current_active_user),
):
    return await task_service.list_tasks(user_id=user.id, limit=limit, offset=offset)


@router.get("/admin/users", response_model=AdminUserListResponse)
async def admin_list_users(
    limit: int = 20,
    offset: int = 0,
    q: str | None = None,
    role: str = "all",
    active: bool | None = None,
    _: User = Depends(current_superuser),
):
    safe_limit = max(1, min(limit, 100))
    safe_offset = max(0, offset)

    async with async_session() as session:
        stmt = select(User)

        if q:
            like = f"%{q.strip().lower()}%"
            stmt = stmt.where(
                func.lower(User.email).like(like)
                | func.lower(func.coalesce(User.nickname, "")).like(like)
                | func.lower(func.coalesce(User.organization, "")).like(like)
            )

        if role == "admin":
            stmt = stmt.where(User.is_superuser.is_(True))
        elif role == "member":
            stmt = stmt.where(User.is_superuser.is_(False))

        if active is not None:
            stmt = stmt.where(User.is_active.is_(active))

        total_stmt = select(func.count()).select_from(stmt.subquery())
        total = int((await session.execute(total_stmt)).scalar_one())

        result = await session.execute(
            stmt.order_by(User.email).offset(safe_offset).limit(safe_limit)
        )
        items = [_to_admin_user_item(item) for item in result.scalars().all()]
        return AdminUserListResponse(total=total, items=items)


@router.get("/admin/users/{user_id}", response_model=AdminUserItem)
async def admin_get_user(
    user_id: uuid.UUID,
    _: User = Depends(current_superuser),
):
    async with async_session() as session:
        user = await session.get(User, user_id)
        if user is None:
            _raise_api_error(status_code=404, detail="User not found")
        return _to_admin_user_item(user)


@router.patch("/admin/users/{user_id}", response_model=AdminUserItem)
async def admin_update_user(
    user_id: uuid.UUID,
    payload: AdminUserUpdateRequest,
    admin: User = Depends(current_superuser),
):
    async with async_session() as session:
        user = await session.get(User, user_id)
        if user is None:
            _raise_api_error(status_code=404, detail="User not found")

        updates = payload.model_dump(exclude_unset=True)

        if user.id == admin.id and updates.get("is_superuser") is False:
            _raise_api_error(status_code=400, detail="Cannot remove your own admin role")

        if user.id == admin.id and updates.get("is_active") is False:
            _raise_api_error(status_code=400, detail="Cannot disable your own account")

        for key, value in updates.items():
            setattr(user, key, value)

        session.add(user)
        await session.commit()
        await session.refresh(user)
        return _to_admin_user_item(user)


@router.post("/admin/users/{user_id}/enable", response_model=AdminUserItem)
async def admin_enable_user(
    user_id: uuid.UUID,
    _: User = Depends(current_superuser),
):
    async with async_session() as session:
        user = await session.get(User, user_id)
        if user is None:
            _raise_api_error(status_code=404, detail="User not found")
        user.is_active = True
        session.add(user)
        await session.commit()
        await session.refresh(user)
        return _to_admin_user_item(user)


@router.post("/admin/users/{user_id}/disable", response_model=AdminUserItem)
async def admin_disable_user(
    user_id: uuid.UUID,
    admin: User = Depends(current_superuser),
):
    async with async_session() as session:
        user = await session.get(User, user_id)
        if user is None:
            _raise_api_error(status_code=404, detail="User not found")
        if user.id == admin.id:
            _raise_api_error(status_code=400, detail="Cannot disable your own account")
        user.is_active = False
        session.add(user)
        await session.commit()
        await session.refresh(user)
        return _to_admin_user_item(user)


@router.post("/admin/users/create", response_model=AdminUserItem)
async def admin_create_user(
    payload: AdminUserCreateRequest,
    admin: User = Depends(current_superuser),
    user_manager=Depends(get_user_manager),
):
    """Admin-only: create a new user account."""
    from app.auth.users import UserCreate

    create_schema = UserCreate(
        email=payload.email,
        password=payload.password,
        nickname=payload.nickname,
        organization=payload.organization,
        is_superuser=payload.is_superuser,
    )
    try:
        created = await user_manager.create(create_schema)
    except Exception as exc:
        detail = str(exc)
        if "REGISTER_USER_ALREADY_EXISTS" in detail or "unique" in detail.lower():
            _raise_api_error(status_code=400, detail="Email already exists")
        raise
    return _to_admin_user_item(created)


@router.get("/admin/assets/tasks", response_model=AdminAssetTaskListResponse)
async def admin_list_asset_tasks(
    limit: int = 20,
    offset: int = 0,
    q: str | None = None,
    status: str | None = None,
    user_id: uuid.UUID | None = None,
    _: User = Depends(current_superuser),
):
    safe_limit = max(1, min(limit, 100))
    safe_offset = max(0, offset)

    async with async_session() as session:
        stmt = select(Task, User.email).join(User, User.id == Task.user_id, isouter=True)

        if q:
            like = f"%{q.strip().lower()}%"
            stmt = stmt.where(
                func.lower(Task.original_filename).like(like)
                | func.lower(func.coalesce(User.email, "")).like(like)
            )

        if status:
            stmt = stmt.where(Task.status == status)

        if user_id is not None:
            stmt = stmt.where(Task.user_id == user_id)

        total_stmt = select(func.count()).select_from(stmt.subquery())
        total = int((await session.execute(total_stmt)).scalar_one())

        result = await session.execute(
            stmt.order_by(Task.created_at.desc()).offset(safe_offset).limit(safe_limit)
        )
        items = []
        for task, email in result.all():
            items.append(
                AdminAssetTaskItem(
                    task_id=task.id,
                    user_id=task.user_id,
                    user_email=email,
                    status=task.status.value,
                    progress=task.progress,
                    total_rows=task.total_rows,
                    processed_rows=task.processed_rows,
                    original_filename=task.original_filename,
                    result_url=task.result_url,
                    created_at=task.created_at,
                    updated_at=task.updated_at,
                )
            )

        return AdminAssetTaskListResponse(total=total, items=items)


@router.get("/admin/assets/tasks/{task_id}", response_model=AdminAssetTaskDetail)
async def admin_get_asset_task_detail(
    task_id: uuid.UUID,
    _: User = Depends(current_superuser),
):
    async with async_session() as session:
        detail_stmt = (
            select(Task, User.email)
            .join(User, User.id == Task.user_id, isouter=True)
            .where(Task.id == task_id)
        )
        detail = (await session.execute(detail_stmt)).first()
        if detail is None:
            _raise_api_error(status_code=404, detail="Task not found")

        task, email = detail

        samples_stmt = (
            select(TaskRecord)
            .where(TaskRecord.task_id == task_id)
            .order_by(TaskRecord.item_index)
            .limit(10)
        )
        records = (await session.execute(samples_stmt)).scalars().all()
        sample_results = []
        for record in records:
            payload = {}
            if record.output_data:
                try:
                    payload = json.loads(record.output_data)
                except Exception:
                    payload = {}

            sample_results.append(
                {
                    "row_index": record.item_index,
                    "category": payload.get("category", record.item_status),
                    "confidence": float(payload.get("confidence", 0.0)),
                    "reason": payload.get("reason") or record.meta,
                }
            )

        return AdminAssetTaskDetail(
            task_id=task.id,
            user_id=task.user_id,
            user_email=email,
            status=task.status.value,
            progress=task.progress,
            total_rows=task.total_rows,
            processed_rows=task.processed_rows,
            original_filename=task.original_filename,
            file_path=task.file_path,
            result_url=task.result_url,
            error=task.error,
            sample_results=sample_results,
        )


@router.get("/admin/assets/files", response_model=AdminFileListResponse)
async def admin_list_asset_files(
    scope: str = "all",
    q: str | None = None,
    _: User = Depends(current_superuser),
):
    scopes = ["uploads", "outputs"] if scope == "all" else [scope]
    if any(item not in {"uploads", "outputs"} for item in scopes):
        _raise_api_error(status_code=400, detail="Invalid file scope")

    items: list[AdminFileItem] = []
    for item_scope in scopes:
        items.extend(_list_scope_files(item_scope))

    if q:
        lowered = q.strip().lower()
        items = [item for item in items if lowered in item.name.lower()]

    items.sort(key=lambda item: item.modified_at, reverse=True)
    return AdminFileListResponse(total=len(items), items=items)


@router.delete("/admin/assets/files/{scope}/{filename}")
async def admin_delete_asset_file(
    scope: str,
    filename: str,
    _: User = Depends(current_superuser),
):
    file_path = _safe_file_path(scope, filename)
    if not os.path.exists(file_path):
        _raise_api_error(status_code=404, detail="File not found")

    os.remove(file_path)
    return {"deleted": True, "scope": scope, "name": os.path.basename(filename)}


@router.get("/admin/assets/storage", response_model=AdminStorageUsage)
async def admin_storage_usage(
    _: User = Depends(current_superuser),
):
    uploads = _list_scope_files("uploads")
    outputs = _list_scope_files("outputs")
    uploads_bytes = sum(item.size for item in uploads)
    outputs_bytes = sum(item.size for item in outputs)
    return AdminStorageUsage(
        uploads_bytes=uploads_bytes,
        outputs_bytes=outputs_bytes,
        total_bytes=uploads_bytes + outputs_bytes,
    )


@router.get("/admin/statistics/dashboard", response_model=AdminDashboardStats)
async def admin_statistics_dashboard(
    days: int = 14,
    top_n: int = 10,
    _: User = Depends(current_superuser),
):
    safe_days = max(1, min(days, 90))
    safe_top_n = max(1, min(top_n, 20))
    now = datetime.now(UTC)
    start_day = (now - timedelta(days=safe_days - 1)).date()
    today_start = datetime.combine(now.date(), datetime.min.time(), tzinfo=UTC)

    async with async_session() as session:
        total_jobs = int((await session.execute(select(func.count(Task.id)))).scalar_one())
        total_rows = int(
            (
                await session.execute(select(func.coalesce(func.sum(Task.total_rows), 0)))
            ).scalar_one()
        )
        active_users = int(
            (
                await session.execute(select(func.count(User.id)).where(User.is_active.is_(True)))
            ).scalar_one()
        )
        today_token_estimate = int(
            (
                await session.execute(
                    select(func.coalesce(func.sum(Task.processed_rows), 0)).where(
                        Task.updated_at >= today_start
                    )
                )
            ).scalar_one()
        ) * max(1, settings.TOKENS_PER_ITEM)

        trend_stmt = (
            select(func.date(Task.created_at), func.count(Task.id))
            .where(Task.created_at >= datetime.combine(start_day, datetime.min.time(), tzinfo=UTC))
            .group_by(func.date(Task.created_at))
            .order_by(func.date(Task.created_at))
        )
        trend_raw = (await session.execute(trend_stmt)).all()
        trend_map: dict[str, int] = {str(day): int(count) for day, count in trend_raw}
        trend: list[AdminTrendItem] = []
        for i in range(safe_days):
            day = start_day + timedelta(days=i)
            day_key = day.isoformat()
            trend.append(AdminTrendItem(day=day_key, jobs=trend_map.get(day_key, 0)))

        distribution_stmt = (
            select(TaskRecord.item_status, func.count(TaskRecord.id))
            .group_by(TaskRecord.item_status)
            .order_by(desc(func.count(TaskRecord.id)))
        )
        distribution_raw = (await session.execute(distribution_stmt)).all()
        pipeline_distribution = [
            AdminDistributionItem(label=(label or "unknown"), count=int(count))
            for label, count in distribution_raw
        ]

        top_users_stmt = (
            select(
                Task.user_id,
                User.email,
                func.count(Task.id),
                func.coalesce(func.sum(Task.total_rows), 0),
            )
            .join(User, User.id == Task.user_id, isouter=True)
            .where(Task.user_id.is_not(None))
            .group_by(Task.user_id, User.email)
            .order_by(desc(func.count(Task.id)), desc(func.coalesce(func.sum(Task.total_rows), 0)))
            .limit(safe_top_n)
        )
        top_users_raw = (await session.execute(top_users_stmt)).all()
        top_users = [
            AdminTopUserItem(
                user_id=user_id,
                email=email,
                jobs=int(job_count),
                rows=int(row_count),
            )
            for user_id, email, job_count, row_count in top_users_raw
        ]

    return AdminDashboardStats(
        overview=AdminOverviewStats(
            total_jobs=total_jobs,
            total_rows=total_rows,
            active_users=active_users,
            today_token_estimate=today_token_estimate,
        ),
        trend=trend,
        pipeline_distribution=pipeline_distribution,
        top_users=top_users,
    )


@router.get("/admin/billing/dashboard", response_model=AdminBillingDashboard)
async def admin_billing_dashboard(
    quota_alert_threshold: int = 1000,
    _: User = Depends(current_superuser),
):
    threshold = max(0, quota_alert_threshold)

    # Override this map for your model pricing strategy (USD per 1k tokens).
    model_cost_per_1k = {
        "default": 0.005,
        "unknown": 0.005,
    }

    async with async_session() as session:
        usage_stmt = (
            select(
                Task.user_id,
                func.coalesce(func.sum(Task.processed_rows), 0),
                func.count(Task.id),
            )
            .where(Task.user_id.is_not(None))
            .group_by(Task.user_id)
        )
        usage_rows = (await session.execute(usage_stmt)).all()
        usage_map = {
            user_id: {
                "rows": int(rows),
                "jobs": int(job_count),
            }
            for user_id, rows, job_count in usage_rows
        }

        users = (await session.execute(select(User).order_by(User.email))).scalars().all()
        user_usage: list[AdminBillingUserUsageItem] = []
        alerts: list[AdminBillingAlertItem] = []
        for user in users:
            usage = usage_map.get(user.id, {"rows": 0, "jobs": 0})
            estimated_tokens_used = usage["rows"] * max(1, settings.TOKENS_PER_ITEM)
            user_usage.append(
                AdminBillingUserUsageItem(
                    user_id=user.id,
                    email=user.email,
                    quota=user.quota,
                    estimated_tokens_used=estimated_tokens_used,
                    job_count=usage["jobs"],
                )
            )

            if user.quota <= threshold:
                alerts.append(
                    AdminBillingAlertItem(
                        user_id=user.id,
                        email=user.email,
                        quota=user.quota,
                        threshold=threshold,
                    )
                )

        channel_stmt = (
            select(
                func.coalesce(Task.model_name, "unknown"),
                func.coalesce(func.sum(Task.processed_rows), 0),
            )
            .group_by(func.coalesce(Task.model_name, "unknown"))
            .order_by(desc(func.coalesce(func.sum(Task.processed_rows), 0)))
        )
        channel_rows = (await session.execute(channel_stmt)).all()

        channel_costs: list[AdminBillingChannelCostItem] = []
        for model_name, rows in channel_rows:
            estimated_tokens = int(rows) * max(1, settings.TOKENS_PER_ITEM)
            rate = model_cost_per_1k.get(model_name, model_cost_per_1k["unknown"])
            channel_costs.append(
                AdminBillingChannelCostItem(
                    model_name=model_name,
                    estimated_tokens=estimated_tokens,
                    estimated_cost=round((estimated_tokens / 1000) * rate, 4),
                )
            )

    return AdminBillingDashboard(
        user_usage=user_usage,
        channel_costs=channel_costs,
        alerts=alerts,
    )


@router.get("/me/overview", response_model=MyOverviewStats)
async def my_overview(user: User = Depends(current_active_user)):
    """Personal overview stats for the current user."""
    async with async_session() as session:
        my_jobs = int(
            (
                await session.execute(select(func.count(Task.id)).where(Task.user_id == user.id))
            ).scalar_one()
        )
        my_rows = int(
            (
                await session.execute(
                    select(func.coalesce(func.sum(Task.total_rows), 0)).where(
                        Task.user_id == user.id
                    )
                )
            ).scalar_one()
        )
        estimated_tokens = int(
            (
                await session.execute(
                    select(func.coalesce(func.sum(Task.processed_rows), 0)).where(
                        Task.user_id == user.id
                    )
                )
            ).scalar_one()
        ) * max(1, settings.TOKENS_PER_ITEM)

    return MyOverviewStats(
        my_jobs=my_jobs,
        my_rows=my_rows,
        quota=user.quota,
        estimated_tokens_used=estimated_tokens,
    )


@router.get("/results/{task_id}", response_model=TaskResults)
async def get_results(task_id: str, user: User = Depends(current_active_user)):
    results = await task_service.get_task_results(task_id, user_id=user.id)
    if results is None:
        _raise_api_error(status_code=404, detail="Task not found")

    status = await task_service.get_task_status(task_id, user_id=user.id)
    return TaskResults(
        task_id=task_id,
        status=status.status,
        total=len(results),
        items=results,
    )


@router.get("/download/{filename}")
async def download_result(filename: str, user: User = Depends(current_active_user)):
    safe_name = os.path.basename(filename)
    file_path = os.path.join(settings.OUTPUT_DIR, safe_name)
    if not os.path.exists(file_path):
        _raise_api_error(status_code=404, detail="File not found")

    return FileResponse(
        path=file_path,
        filename=filename,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )
