# 二次开发规范清单

这份清单面向准备接入真实业务的开发同学，目标是让团队按同一套方式扩展任务处理能力，并尽量做到“新增业务只改一个文件”。

## 1. 接入前先确认

- 已完成本地环境初始化
- 已能跑通：
  - `uv run pytest`
  - `Set-Location frontend\admin`
  - `npm run type-check`
  - `npm run build`
- 已阅读：
  - `README.md`
  - `docs\development-guide.md`
  - `docs\project-review.md`

## 2. 业务接入默认路径

新增业务时，优先在这里落代码：

- `app\services\task_processing\plugins`

推荐方式：

1. 复制 `keyword_tag_demo.py`
2. 改类名
3. 改 `definition.key`
4. 改 `definition.name`
5. 改 `definition.description`
6. 实现自己的 `process_row`

正常情况下，不要修改以下文件：

- `app\services\task_service.py`
- `app\services\task_processing\registry.py`
- `app\services\task_processing\adapters.py`

只有在你真的需要“新输入格式”或“新运行机制”时，才考虑改这些基础设施文件。

## 3. 插件文件必须满足的约定

### 必填项

- 继承 `TaskProcessingStrategy`
- 定义 `definition`
- 实现 `process_row`

### 推荐项

- 在 `validate_params` 中校验参数
- 在 `meta` 中放便于排查的问题线索
- `output_value` 直接对应导出 Excel 中的目标列值

### 不建议

- 在插件里直接写数据库逻辑
- 在插件里直接写文件读写
- 在插件里直接管理任务状态
- 在插件里写与业务无关的通用基础设施逻辑

## 4. 参数设计规范

- 所有业务参数从 `params_json` 进入
- `processor_key` 单独标识处理器选择
- 参数名尽量稳定、语义清晰、可读
- 如果参数结构复杂，优先先在 `validate_params` 中做强校验

建议：

- 布尔字段用 `is_` / `enable_` 前缀
- 列表字段命名体现复数含义
- 不要混用中文键名和英文键名

## 5. 输出设计规范

插件返回 `TaskRowResult` 时：

- `output_value`：最终写入结果列
- `category`：后台统计/结果分类
- `confidence`：置信度或估计值，没有就给稳定默认值
- `reason`：给运营或排查看的简要原因
- `meta`：可选调试信息

要求：

- `output_value` 必须可序列化、可写入表格
- `reason` 尽量短而明确
- `meta` 不要塞入敏感信息

## 6. 新增输入格式时的规则

如果你的业务不再使用 Excel，而是 CSV、JSONL 或其他格式：

1. 新增一个 adapter
2. 在 adapter 中处理读写与列校验
3. 让新的 strategy 指向对应 `adapter_key`

不要把“输入格式判断”塞回 strategy。

## 7. 接口调用规范

推荐调用顺序：

1. 先调用 `GET /api/v1/processors` 确认可用处理器
2. 再调用 `POST /api/v1/tasks/submit`

提交任务时至少要提供：

- `file`
- `target_column`
- `output_column`
- `processor_key`
- `params_json`

## 8. 开发完成后的自检清单

- 新插件只改了一个文件，或至多新增了一个插件文件
- `definition.key` 命名清晰且唯一
- `validate_params` 能及时挡住非法输入
- `process_row` 没有写数据库、副作用或文件操作
- `uv run pytest` 通过
- 如影响前端交互，已补充前端文档或接口说明
- 已更新 README 或开发文档中的示例

## 9. 提交代码前建议

- 给新插件补至少一个最小测试
- 为参数示例准备一段可直接复制的 `params_json`
- 明确该插件适用于什么场景、不适用于什么场景
- 如果会影响成本、配额或统计口径，务必同步更新文档

## 10. 团队约定一句话版本

新增业务，优先只新增 `plugins` 目录下的一个策略文件；只有当业务真的突破“输入格式”或“运行机制”的边界时，才去改 adapter 或 task service。
