# 开发与运行说明

## 1. 适用范围

本文档用于帮助开发者快速理解并运行当前管理后台模板，覆盖后端、前端、数据库迁移与容器部署。

## 2. 技术栈

### 后端

- Python 3.11+
- FastAPI
- SQLModel / SQLAlchemy Async
- FastAPI Users
- Alembic
- PostgreSQL
- Redis

### 前端

- Vue 3
- TypeScript
- Vite
- Pinia
- Naive UI

## 3. 环境变量

复制环境模板：

```powershell
Copy-Item .env.example .env
```

关键变量说明：

- `APP_NAME`：应用名称
- `API_V1_STR`：接口前缀，默认 `/api/v1`
- `JWT_SECRET`：JWT 密钥，必须替换
- `DATABASE_URL`：异步 PostgreSQL 连接串
- `REDIS_URL`：Redis 连接串
- `UPLOAD_DIR`：上传目录
- `OUTPUT_DIR`：输出目录
- `TOKENS_PER_ITEM`：每条任务记录的 Token 估算系数

## 4. 后端启动

安装依赖并启动：

```powershell
uv sync --group dev
uv run uvicorn app.main:app --reload
```

说明：

- 启动时会尝试连接 Redis
- 启动时会执行 `SQLModel.metadata.create_all`
- 当前数据库初始化带重试逻辑，适合容器慢启动场景

## 5. 数据库迁移

应用迁移：

```powershell
uv run alembic upgrade head
```

生成新迁移：

```powershell
uv run alembic revision --autogenerate -m "your message"
```

说明：

- 当前已包含初始迁移：`alembic\versions\001_initial_tables.py`
- `alembic\env.py` 已配置异步引擎

## 6. 前端启动

进入前端目录并安装依赖：

```powershell
Set-Location frontend\admin
npm ci
```

建议使用 Node `22.x` LTS。当前已在 Node `21.6.1`、npm `10.2.4` 环境验证通过，但安装时会出现 `vite` 的 `EBADENGINE` 警告，因此推荐在团队环境统一到 Node 22。

开发模式：

```powershell
npm run dev
```

生产构建：

```powershell
npm run build
```

类型检查：

```powershell
npm run type-check
```

联网验证结果：

- `npm ci`：通过
- `npm run type-check`：通过
- `npm run build`：通过
- 构建阶段有 Vite chunk size warning，主要集中在 `naive-ui` 产物体积较大，但不影响当前构建成功

## 7. Docker 部署

完整栈启动：

```powershell
docker compose up --build
```

服务说明：

- `api`：FastAPI 后端
- `postgres`：主数据库
- `redis`：缓存
- `frontend`：Nginx 承载静态页面并反向代理 `/api`

## 8. 管理后台主要能力

- 用户管理
- 任务列表与任务详情
- 文件管理与存储统计
- 运营统计看板
- 配额/计费看板

## 9. 插件式任务处理器接入

### 架构说明

当前任务处理链路已拆成三层：

- `app\services\task_service.py`
  - 任务编排、任务状态流转、TaskRecord 持久化、结果文件导出
- `app\services\task_processing\adapters.py`
  - 输入/输出格式适配层，当前内置 `ExcelTaskAdapter`
- `app\services\task_processing\plugins`
  - 业务策略插件目录，自动发现，无需手工维护 registry 列表

### 内置处理器

- `template_echo`
  - 默认占位处理器，兼容原始模板行为
- `keyword_tag_demo`
  - 最小可跑示例
  - 适合作为“新增业务只改一个文件”的起点

### 一次接入的最小步骤

1. 复制 `app\services\task_processing\plugins\keyword_tag_demo.py`
2. 修改类名与 `definition.key`
3. 只实现 `validate_params`（可选）和 `process_row`
4. 保持文件放在 `plugins` 目录下
5. 通过接口提交任务时传入新的 `processor_key`

只要遵守上述约定，通常不需要再修改 `task_service.py`、`registry.py` 或路由层。

### 提交接口约定

`POST /api/v1/tasks/submit`

关键表单字段：

- `file`：Excel 文件
- `target_column`：输入列名
- `output_column`：输出列名
- `processor_key`：处理器标识，例如 `keyword_tag_demo`
- `params_json`：处理器参数 JSON

示例：

```text
processor_key=keyword_tag_demo
params_json={"keyword_rules":{"risk":["退款","投诉"],"vip":["VIP","高级会员"]}}
```

查看可用处理器：

```text
GET /api/v1/processors
```

### 鉴权说明

- 首个注册用户会自动升级为 `superuser`
- 后台管理类接口依赖 `current_superuser`
- 普通用户只能访问自己的任务数据

### 前后端联调

- Vite 开发服务器默认把 `/api` 代理到 `http://localhost:8000`
- 管理端路由基准路径是 `/admin/`

## 10. 二次开发建议

- 业务逻辑尽量放进单独插件文件，不要把判断堆回 `task_service.py`
- 插件返回的 `output_value` 应直接对应最终输出列值
- `category`、`reason`、`meta` 用于结果分析和后台排查
- 参数校验优先在 `validate_params` 中完成，尽量让错误在提交阶段暴露
- 如果你需要新的输入格式，再新增 adapter，而不是污染现有 Excel 处理流程

详细清单见：`docs\secondary-development-checklist.md`

## 11. 验证建议

建议最少执行以下命令：

```powershell
uv run pytest
Set-Location frontend\admin
npm run build
```

当前仓库现状：

- 后端尚未提供自动化测试用例
- 当前已新增一组最小后端测试，覆盖处理器自动发现与示例策略行为
- 前端已在联网环境完成 `npm ci`、`npm run type-check`、`npm run build` 验证
- 当前 Node 21 可用，但建议切换到 Node 22 LTS 以消除 `EBADENGINE` 警告

## 12. 推荐后续工作

按优先级建议：

1. 替换默认密钥与收紧 CORS
2. 补充后端与前端自动化测试
3. 基于插件机制沉淀真实业务流水线
4. 为关键管理动作增加审计日志
5. 为上传与 WebSocket 增加更严格的安全控制
