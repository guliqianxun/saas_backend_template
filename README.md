# SaaS 管理后台模板

一个基于 `FastAPI + SQLModel + PostgreSQL + Redis + Vue 3 + Naive UI` 的管理后台模板项目，适合作为 SaaS 后台、运营平台或内部管理系统的起点。

## 项目概览

- 后端：`FastAPI`、`SQLModel`、`FastAPI Users`、`Alembic`
- 前端：`Vue 3`、`Vite`、`Pinia`、`Naive UI`
- 基础设施：`PostgreSQL`、`Redis`、`Docker Compose`、`Nginx`
- 核心能力：
  - JWT 登录注册与权限控制
  - 用户管理、资产管理、统计看板、计费看板
  - Excel 文件上传、任务处理、结果导出
  - 多租户任务隔离（`user_id` 维度）

> 当前仓库更接近“可二次开发模板”。现在已内置插件式任务处理器架构：`task_service.py` 负责编排，真正的业务逻辑通过 `strategy/adapter` 插件注入。

## 目录结构

```text
app/
  api/          HTTP 与 WebSocket 接口
  auth/         用户模型、JWT 鉴权、FastAPI Users 集成
  core/         配置与 Redis 缓存
  db/           数据模型、数据库引擎、仓储层
  schemas/      接口请求/响应模型
  services/
    task_service.py                 任务编排入口
    task_processing/                插件式任务处理器
      adapters.py                   输入/输出适配器
      registry.py                   插件自动发现与注册
      plugins/                      业务策略插件
frontend/
  admin/        Vue 3 管理端
  Dockerfile    前端镜像构建
  nginx.conf    Nginx 反向代理与静态资源配置
alembic/        数据库迁移
datas/          上传文件与处理结果目录
static/         静态页面与资源
docs/           审查报告与开发说明
```

## 本地开发

### 1. 后端

```powershell
Copy-Item .env.example .env
uv sync --group dev
uv run uvicorn app.main:app --reload
```

默认地址：

- Swagger：`http://127.0.0.1:8000/docs`
- 健康检查：`http://127.0.0.1:8000/health`

### 2. 前端

```powershell
Set-Location frontend\admin
npm ci
npm run dev
```

建议使用 Node `22.x` LTS。当前项目在 Node `21.6.1` 下已验证可安装和构建，但 `vite` 会给出 `EBADENGINE` 警告，因此不建议把 Node 21 作为团队标准版本。

默认前端开发地址：

- 管理端：`http://127.0.0.1:3100/admin/`

开发模式下，Vite 会把 `/api` 请求代理到 `http://localhost:8000`。

### 3. Docker 一键启动

```powershell
docker compose up --build
```

启动后可访问：

- 管理端：`http://127.0.0.1:3000/admin/`
- 后端健康检查：`http://127.0.0.1:3000/health`

## 常用命令

### 后端

```powershell
uv sync --group dev
uv run uvicorn app.main:app --reload
uv run alembic upgrade head
uv run pytest
```

### 前端

```powershell
Set-Location frontend\admin
npm ci
npm run type-check
npm run build
```

已验证：在联网环境下，上述前端命令可正常通过。

## 业务扩展入口

最关键的改造点集中在以下位置：

- `app\services\task_service.py`
  - 负责任务编排、状态更新、持久化、结果导出
- `app\services\task_processing\plugins`
  - 业务策略插件目录
  - 新增业务时，优先只新增一个插件文件
- `app\services\task_processing\plugins\keyword_tag_demo.py`
  - 最小可跑示例
  - 建议复制该文件作为新业务起点
- `app\api\endpoints.py`
  - 提供任务提交、处理器列表、结果查询、管理后台接口
- `app\db\models.py`
  - 当前 `Task` / `TaskRecord` 设计偏模板化，可随业务演进
- `frontend\admin\src\views`
  - 管理端各页面实现

## 插件式任务处理器

当前任务处理链路已改造成 `strategy + adapter` 架构：

- `TaskService` 只做任务编排，不直接承载业务规则
- `adapter` 负责输入输出格式，目前内置 `excel`
- `strategy` 负责逐行处理逻辑，插件从 `app\services\task_processing\plugins` 自动发现

内置处理器：

- `template_echo`：默认占位处理器
- `keyword_tag_demo`：最小可跑示例，按关键词给文本打标签

查看可用处理器：

```powershell
GET /api/v1/processors
```

提交任务时可通过 `processor_key` 指定处理器：

```text
file=<excel file>
target_column=text
output_column=label
processor_key=keyword_tag_demo
params_json={"keyword_rules":{"risk":["退款","投诉"],"vip":["VIP","高级会员"]}}
```

如果你要做二次开发，请优先阅读：

- `docs\secondary-development-checklist.md`
- `docs\development-guide.md`

## 当前审查结论

本轮已完成一次项目审查与仓库整理，结论简述如下：

- 项目结构清晰，适合作为后台模板继续演进
- Docker 与本地开发链路基本完整
- 文档基础存在，但原 README 对实际风险、验证方式和仓库约束说明不够充分
- 需要优先关注以下问题：
  - 默认 `JWT_SECRET` 仍是占位值
  - 后端 CORS 当前为全开放
  - 自动化测试缺失
  - WebSocket 进度接口未做鉴权
  - 前端构建存在较大的 `naive-ui` chunk 告警，后续可继续优化拆包
  - 当前虽已支持插件式处理器，但仍缺少独立 worker / 重试 / 审计等生产级能力

详细内容见：

- `docs\project-review.md`
- `docs\development-guide.md`
- `docs\secondary-development-checklist.md`

## Git 与仓库约定

仓库已补充/整理以下基础文件：

- 根目录 `.gitignore`
- 前端子目录 `.gitignore`
- `.gitattributes`

建议首次使用时执行：

```powershell
git init -b main
git status
```

## 上线前最少检查项

- 替换 `.env` 中的 `JWT_SECRET`
- 把 `app\main.py` 中的 CORS 白名单收紧到实际域名
- 确认 PostgreSQL / Redis 生产凭据
- 跑通前后端构建与数据库迁移
- 基于插件机制实现你的业务处理器

## 说明

该项目当前定位是“可运行的管理后台模板”，不是直接面向生产的完整成品。若你计划继续演进，建议先阅读 `docs\project-review.md`，再按优先级补安全、测试和可观测性。
