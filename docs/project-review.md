# 项目审查报告

## 1. 审查目标

本次审查聚焦三件事：

- 评估该管理后台模板的结构与可维护性
- 识别显性风险、实现错位与上线前缺口
- 补充文档并整理 Git 仓库基础设施

## 2. 总体结论

这是一个结构清晰、边界明确的后台模板项目，适合作为 SaaS 管理端或内部运营平台的起点。

优点：

- 前后端职责分离清楚
- FastAPI + Vue 3 + Docker Compose 组合合理
- 用户、任务、资产、统计、计费等后台常见能力已经成型
- 数据模型与仓储层抽象较整洁

短板：

- 当前更偏模板，不是可直接生产上线的完成态
- 安全与可观测性仍需补强
- 自动化测试缺失
- 部分前后端语义存在错位

## 3. 架构盘点

### 后端

- 入口：`app\main.py`
- 鉴权：`app\auth\users.py`
- 接口：`app\api\endpoints.py`
- 数据层：`app\db\models.py`、`app\db\repository.py`
- 任务处理：`app\services\task_service.py`
- 配置：`app\core\config.py`
- 缓存：`app\core\cache.py`

### 前端

- 目录：`frontend\admin`
- 路由：`src\router\index.ts`
- 状态管理：`src\stores`
- 页面：`src\views`
- HTTP 封装：`src\api`

### 部署

- 编排：`docker-compose.yml`
- 后端镜像：`Dockerfile`
- 前端镜像与反代：`frontend\Dockerfile`、`frontend\nginx.conf`
- 数据迁移：`alembic`

## 4. 已确认的问题

### 高优先级

1. 默认 `JWT_SECRET` 仍为占位值
2. CORS 目前为全开放：`allow_origins=["*"]`
3. WebSocket 进度接口未做鉴权
4. 自动化测试缺失，`pytest` 无测试用例
5. `TaskService` 仍是模板占位实现，不是业务生产逻辑

### 中优先级

1. 文件上传缺少大小控制
2. 管理动作缺少审计日志
3. Redis 采取“静默降级”，文档原先未说明
4. 前端部分页面对后端字段语义理解不一致

### 本轮已直接修正

1. 修正任务进度显示逻辑，避免把后端 0–100 的百分比再次乘以 100
2. 修正计费页“告警阈值”文案，使其与后端实际的“剩余额度阈值”语义一致
3. 修复 `frontend\admin\.gitignore` 编码异常
4. 补充根目录 `.gitignore` 与 `.gitattributes`
5. 将占位任务处理器重构为插件式 `strategy + adapter` 架构
6. 新增最小可跑处理器示例与后端测试

## 5. 验证结果

### 后端

执行：

```powershell
uv run pytest
```

结果：

- 当前已补充 4 个最小后端测试
- `pytest` 验证通过

结论：

- 这不是代码运行失败，而是测试资产缺失
- 当前已完成处理器自动发现与示例策略的基础验证
- 后续仍建议继续补接口级 smoke test 和数据库链路测试

### 前端

基线执行：

```powershell
Set-Location frontend\admin
npm run build
```

结果：

- 在未安装依赖时失败，属于环境未就绪
- 应先执行 `npm ci`，再进行构建校验

联网补充验证：

```powershell
Set-Location frontend\admin
npm ci
npm run type-check
npm run build
```

补充结果：

- 已在联网环境成功完成依赖安装、类型检查与生产构建
- 当前 Node 版本为 `21.6.1`，npm 为 `10.2.4`
- `vite` 对 Node 21 给出 `EBADENGINE` 警告，说明该版本不在推荐范围内，但本次构建仍然成功
- 构建产物存在 chunk size warning，其中 `naive-ui` 相关包体较大，建议后续继续做按需拆分或优化 `manualChunks`

## 6. 建议的整改优先级

### P0：上线前必须完成

- 替换 JWT 密钥
- 收紧 CORS 白名单
- 确认数据库与 Redis 生产凭据
- 为上传接口增加大小限制
- 为 WebSocket 增加鉴权

### P1：建议尽快完成

- 补后端自动化测试
- 补前端构建/类型检查的 CI
- 给管理类动作增加审计日志
- 把任务处理逻辑替换为真实业务流程

### P2：持续优化项

- 增加更详细的 API/运维文档
- 增加结构化日志与监控指标
- 梳理更细的权限模型

## 7. 仓库整理结果

本轮已完成：

- 重写 `README.md`
- 新增 `docs\development-guide.md`
- 新增 `docs\project-review.md`
- 补充 `.gitattributes`
- 扩充根目录 `.gitignore`
- 修复前端子目录 `.gitignore`

如果需要继续整理，可追加：

- 初始化 Git 仓库并建立首个提交
- 增加 CI 配置
- 增加 Issue / PR 模板

## 8. 推荐下一步

如果你要继续把它往“可交付项目”推进，建议顺序如下：

1. 先完成安全加固
2. 再补自动化测试与 CI
3. 再在插件架构上接入真实业务处理器
4. 最后补监控、审计与上线文档

## 9. 下一步开发优化计划

### 阶段一：安全与稳定性

- 收紧 CORS
- 替换默认密钥与生产凭据
- 增加上传大小限制
- 为 WebSocket 增加鉴权

### 阶段二：任务处理运行时升级

- 引入独立 worker / 队列，替代进程内 `BackgroundTasks`
- 增加失败重试、超时控制、任务取消
- 为处理器增加更清晰的运行日志和审计信息

### 阶段三：插件生态完善

- 增加更多 adapter（如 CSV / JSONL）
- 增加处理器参数 schema 或配置校验能力
- 补一个“团队推荐的业务插件模板包”
- 视需要增加后台可视化选择处理器的能力

### 阶段四：工程质量

- 补接口级测试、数据库集成测试、前端页面 smoke test
- 增加 CI 流程，串联 pytest、type-check、build
- 完善发布前 checklist 与回归验证流程

### 阶段五：性能与可观测性

- 优化前端 chunk 拆分，降低 `naive-ui` 主包体积
- 增加结构化日志、指标与告警
- 持续评估任务批处理性能与存储成本
