# Run Persistence Management Design

## Goal

为主后端的一次学习 `run` 建立可重启恢复的持久化管理能力，一次性覆盖以下状态对象：

- `run`
- `run event`
- `queue task`
- `retrieval snapshot`
- `learning event`

目标不是重写现有业务编排，而是在保持现有应用层、编排层、API 层调用方式基本不变的前提下，把底层仓储从纯内存实现扩展为可切换实现，并默认落到 SQLite。

## Scope

本次设计覆盖：

- SQLite 持久化表结构
- 持久化仓储实现与依赖注入切换
- 进程重启后的 `run/task` 恢复与状态修正
- 针对持久化与恢复行为的测试策略

本次设计不覆盖：

- 远程数据库
- Alembic 或独立迁移框架
- 多进程/多实例抢占调度
- 基于 event sourcing 的整套重建架构
- 前端 run history/detail UI 改造

## Existing Context

当前后端已经有以下稳定边界：

- `CreateRunService` 负责创建 run 并写入初始事件
- `DemoRunOrchestrator` 负责推进 run 状态和卡片生成
- `TaskQueue` 负责队列调度、取消、重试、公平派发
- `DependencyContainer` 负责装配仓储、服务和 orchestrator
- 持久化层目前是 5 类内存仓储：
  - `InMemoryRunRepository`
  - `InMemoryEventRepository`
  - `InMemoryTaskRepository`
  - `InMemoryRetrievalSnapshotRepository`
  - `LearningEventRepository`

当前问题是：一旦进程退出，活跃 run、队列任务、事件轨迹、snapshot 和学习行为都会丢失，无法完成“run 任务持久化管理”。

## Design Principles

1. 保持业务边界稳定
   现有 service、orchestrator、controller 尽量继续通过仓储对象交互，不因 SQLite 引入大面积重构。

2. 先保证聚合可落盘，再考虑细粒度关系化
   `Run`、`QueueTask`、`RetrievalSnapshot` 仍然以聚合对象为主，常查字段结构化，复杂嵌套 JSON 序列化保存。

3. 恢复是“修正后继续执行”，不是“重放整次 run”
   重启后只恢复数据库状态与队列可运行任务，不重新生成已成功结果。

4. 保留内存仓储
   内存仓储继续用于快速单元测试，并作为 SQLite 仓储的契约参考。

## Architecture

### Repository Strategy

新增 SQLite 版本仓储：

- `SqliteRunRepository`
- `SqliteRunEventRepository`
- `SqliteTaskRepository`
- `SqliteRetrievalSnapshotRepository`
- `SqliteLearningEventRepository`

这些仓储保持与现有内存仓储相同或等价的方法边界，供以下模块复用：

- 应用层 services
- `DemoRunOrchestrator`
- `TaskQueue`
- reader/handler adapters

为避免依赖注入切换时继续把类型系统绑定在内存实现上，本次需要同时引入仓储协议层：

- `RunRepositoryProtocol`
- `RunEventRepositoryProtocol`
- `TaskRepositoryProtocol`
- `RetrievalSnapshotRepositoryProtocol`
- `LearningEventRepositoryProtocol`

要求：

- `DependencyContainer`、adapters、orchestrator、services 的类型注解改为依赖协议，而不是具体 `InMemory*Repository`
- SQLite 与内存实现共同实现这些协议
- 后续新增实现时，不需要再次批量修改调用层签名

### Storage Selection

`DependencyContainer` 增加存储模式选择逻辑：

- 默认：SQLite
- 可选：内存模式

建议使用环境变量：

- `APP_STORAGE_MODE=sqlite|memory`
- `APP_SQLITE_PATH=backend/data/app.db`

行为规则：

- 未设置时默认 `sqlite`
- SQLite 文件不存在时自动创建
- 初始化时自动执行建表

### SQLite Concurrency Model

SQLite 实现必须显式定义并发与事务策略，避免任务队列的并发读写在恢复后变得不稳定。

约束如下：

- 使用 Python 标准库 `sqlite3`
- 连接工厂按“每次仓储调用短连接”或“每仓储线程本地连接”二选一实现，但不能共享一个裸连接给所有并发协程直接复用
- 启用 `PRAGMA journal_mode=WAL`
- 启用 `PRAGMA busy_timeout=5000`
- 所有写操作在显式事务内执行
- 单条读改写路径要么使用 `BEGIN IMMEDIATE`，要么通过版本检查/唯一键约束保证不会静默覆盖

推荐策略：

- 仓储每次调用创建短生命周期连接
- 统一通过 helper 执行 PRAGMA 初始化
- 写操作用 `with connection:` 包裹事务

这样可以在不引入额外异步数据库框架的前提下，兼容当前 `TaskQueue` 的并发 `get/save` 模式。

### Recovery Service

新增 `RunRecoveryService`，职责只包含：

- 扫描未终态 `run`
- 修正重启后不一致的 task/run 状态
- 返回恢复摘要
- 为后续调度提供干净状态

它不负责业务生成，不直接替代 orchestrator。

另外新增一个启动恢复驱动器，职责为：

- 在应用启动时调用 `RunRecoveryService.recover()`
- 收集恢复后仍有可运行任务的 `run_id`
- 显式触发对应 run 的队列继续执行

推荐落点：

- `create_app()` 的 startup hook
- 或 `DependencyContainer` 初始化后的显式 `startup()` 方法

无论采用哪种落点，都必须在 spec 和实现里保证“恢复后会继续驱动队列”，而不是只把 `running` 改回 `queued` 就结束。

额外约束：

- 建表、数据库文件创建、恢复扫描、恢复驱动都不能发生在模块导入时
- `container = DependencyContainer()` 这样的导入副作用不得隐式触发 SQLite I/O
- `app = create_app()` 期间可以注册 startup hook，但不能在导入阶段直接执行恢复

这样可以避免现有单测、脚本和 REPL 只因为 import 模块就修改本地数据库状态。

## Data Model

### 1. `runs`

用途：

- 存储 run 主聚合
- 支持按最近更新时间列出 run
- 支持按 `run_id` 和 `idempotency_key` 恢复
- 支持恢复阶段读取终态/非终态状态

结构化列：

- `run_id` TEXT PRIMARY KEY
- `student_id` TEXT NULL
- `status` TEXT NOT NULL
- `current_stage` TEXT NULL
- `cancel_state` TEXT NULL
- `generation_revision` INTEGER NOT NULL
- `idempotency_key` TEXT NULL UNIQUE
- `created_at` TEXT NOT NULL
- `updated_at` TEXT NOT NULL
- `run_deadline_at` TEXT NULL

JSON 列：

- `learner_profile_json`
- `learning_path_json`
- `cards_by_stage_json`
- `stage_slots_json`
- `sidebar_summary_json`
- `tutor_state_json`
- `failure_json`
- `retrieval_snapshot_summary_json`
- `assessment_summary_json`

说明：

- `Run` 继续作为读写聚合对象
- 列表与恢复依赖结构化列
- 富结构数据通过 JSON 序列化完整保存

索引：

- `idx_runs_status_updated_at(status, updated_at DESC)`
- `idx_runs_updated_at(updated_at DESC)`

### 2. `run_events`

用途：

- 记录 run 生命周期与流式事件轨迹
- 供 SSE 追踪、详情页回放和排障使用

字段：

- `event_id` TEXT PRIMARY KEY
- `run_id` TEXT NOT NULL
- `event_type` TEXT NOT NULL
- `stage` TEXT NULL
- `payload_json` TEXT NOT NULL
- `created_at` TEXT NOT NULL

索引：

- `idx_run_events_run_created(run_id, created_at, event_id)`

说明：

- append-only
- 不做更新覆盖

### 3. `queue_tasks`

用途：

- 记录任务队列状态
- 支持重启恢复、重试、依赖判定和去重

字段：

- `task_id` TEXT PRIMARY KEY
- `run_id` TEXT NOT NULL
- `task_type` TEXT NOT NULL
- `stage_id` TEXT NOT NULL
- `target_card_type` TEXT NULL
- `generation_revision` INTEGER NOT NULL
- `snapshot_id` TEXT NULL
- `status` TEXT NOT NULL
- `attempt` INTEGER NOT NULL
- `max_attempts` INTEGER NOT NULL
- `created_at` TEXT NOT NULL
- `updated_at` TEXT NOT NULL
- `depends_on_json` TEXT NOT NULL
- `payload_json` TEXT NOT NULL
- `result_json` TEXT NULL
- `error_json` TEXT NULL
- `dedupe_key` TEXT NOT NULL UNIQUE

索引：

- `idx_queue_tasks_run_id(run_id)`
- `idx_queue_tasks_status_created(status, created_at, task_id)`

说明：

- 当前内存 dedupe index 改为数据库唯一约束 + 查询
- `dedupe_key` 由应用侧规范化生成，格式为：
  `"{run_id}:{generation_revision}:{stage_id}:{task_type}:{target_card_type_or_sentinel}"`
- `target_card_type is None` 时必须映射为固定哨兵值，例如 `__none__`
- 任务依赖仍保留为 task id 列表 JSON，不在本次拆关联表

### 4. `retrieval_snapshots`

用途：

- 保存一次 run 冻结出的知识检索快照
- 供后续生成和重启恢复继续使用

结构化列：

- `snapshot_id` TEXT PRIMARY KEY
- `knowledge_version` TEXT NOT NULL
- `unit_count` INTEGER NOT NULL

JSON 列：

- `unit_ids_json`
- `matched_units_json`
- `affinity_buckets_json`

说明：

- 维持 `RetrievalSnapshot` 原模型结构
- 当前模型没有 `run_id` 字段，因此本次不额外制造伪关联列

### 5. `learning_events`

用途：

- 保存答题、反馈等学习行为事件
- 支持最近练习/最近反馈计算

字段：

- `event_id` TEXT PRIMARY KEY
- `run_id` TEXT NOT NULL
- `student_id` TEXT NULL
- `event_type` TEXT NOT NULL
- `card_id` TEXT NULL
- `stage_id` TEXT NULL
- `created_at` TEXT NOT NULL
- `payload_json` TEXT NOT NULL

索引：

- `idx_learning_events_run_type_created(run_id, event_type, created_at)`

说明：

- 当前 `LearningEvent` 已有稳定 `event_id`，不需要额外补字段

## Serialization Rules

- 所有 JSON 列统一使用标准 `json.dumps(..., ensure_ascii=False, sort_keys=True)` 序列化
- 空对象与空数组要落成合法 JSON，而不是 `NULL`
- 真正可缺失的字段才使用 `NULL`
- 仓储读回时统一反序列化，再交给领域模型 `from_mapping`

## Recovery Flow

### Trigger Point

应用启动时，在 `DependencyContainer` 完成 SQLite 仓储装配后触发一次恢复。

恢复顺序：

1. 初始化数据库和表
2. 创建仓储与服务
3. 运行 `RunRecoveryService.recover()`
4. 对恢复后仍需继续处理的 run 显式触发队列执行
5. 启动后续正常请求处理

### Target Runs

恢复服务扫描所有非终态 run：

- `queued`
- `streaming`
- `cancelling`

终态 run 不参与恢复：

- `completed`
- `partial_completed`
- `failed`
- `cancelled`

### Task State Repair

对于命中的 run，读取其所有任务并执行以下修正：

- `running` -> `queued`
  - 进程已重启，旧协程已失效，不能继续视为运行中
  - `attempt` 保留
  - `updated_at` 刷新
  - `error` 可追加恢复提示：`Recovered after process restart`

- `queued`
  - 保持不变

- `succeeded`
  - 保持不变

- `failed`
  - 保持不变

- `cancelled`
  - 保持不变

- `timed_out`
  - 保持不变

### Run State Repair

对每个恢复目标 run，根据任务集收敛：

1. `run.status == streaming`

- 如果仍存在 `queued` 或修正后的 `queued` 任务，保持 `streaming`
- 如果不存在未完成任务，不在恢复服务里发明新的终态判定规则
- 终态收敛必须复用现有 orchestrator 图式判定逻辑，特别是已经存在的：
  - 规划失败 -> `failed`
  - 生成部分失败但已有可展示卡片 -> `partial_completed`
  - 质量检查失败 -> `failed`
  - 全部完成 -> `completed`
- 恢复服务可以调用一个抽出的“终态收敛 helper”，但这个 helper 的语义必须直接来源于现有 `DemoRunOrchestrator`，不能另起一套“关键任务”概念

2. `run.status == cancelling`

- 如果仍有未终态任务，继续保留 `cancelling`，随后由取消流程收敛
- 如果任务都已终态，收敛成 `cancelled`

3. `run.status == queued`

- 若存在可运行任务，保持 `queued` 或升级为 `streaming` 均可
- 为减少语义漂移，本次保持现状，让真正执行时再由业务逻辑更新

### Queue Continuation

恢复阶段不复原内存中的 `_running` 协程映射。

理由：

- 进程重启后这些协程已经不存在
- 只要把 `running` 任务回退为 `queued`，`TaskQueue.run_until_idle()` 就能重新接管

取消态规则：

- 对于 `cancelled` run，不再派发新任务
- 对于 `cancelling` run，恢复后仍允许取消流程收敛，但不应错误派发新的业务生成任务

进程内队列状态初始化规则：

- `_running` 启动时始终为空，不做持久化恢复
- `_cancelled_runs` 启动时始终为空，取消判断统一回到 run 持久化状态本身
- `_run_turns` 启动时不恢复旧值，只从当前 runnable tasks 重新计算

这样能避免把进程内调度缓存误当成持久化真相。

### Queue Resume Contract

恢复后的继续执行必须有明确契约：

1. `RunRecoveryService` 只修正状态，不直接调用复杂业务生成逻辑
2. 启动恢复驱动器对“仍需继续执行”的 run 调用统一入口
3. 统一入口应复用现有 queue-mode run 驱动能力，而不是新造恢复专用编排路径

推荐做法：

- 为 orchestrator 增加 `resume_run(run_id)` 或等价入口
- 该入口只负责：
  - 读取 run 当前状态
  - 若任务图已存在，则直接 `await task_queue.run_until_idle()`
  - 若任务图不完整，再按现有 queue-mode 规则补齐缺失任务

这样恢复逻辑和首次执行逻辑之间不会长期分叉。

## Repository Contracts

SQLite 仓储需要覆盖以下等价能力。

### Run repository

- `save`
- `get_by_run_id`
- `get_model_by_run_id`
- `get_by_idempotency_key`
- `list_all`
- `set_cards_for_stage`
- `append_sidebar_event`
- `upsert_card_for_slot`
- `mark_terminal_status`

### Run event repository

- `append`
- `list_by_run_id`
- `list_models_by_run_id`

### Task repository

- `save`
- `get`
- `list_by_run`
- `list_runnable_tasks`
- `find_duplicate`

### Retrieval snapshot repository

- `save`
- `get`

### Learning event repository

- `append`
- `list_by_run`
- `list_recent_practice`
- `list_recent_feedback`

## Implementation Plan

### Phase 1: Shared SQLite Infrastructure

- 新增 SQLite 连接工厂
- 新增建表初始化模块
- 统一 JSON 编解码助手

### Phase 2: SQLite Repositories

- 实现 5 类 SQLite 仓储
- 补齐与内存版一致的行为细节
- 在仓储级测试中复用现有模型样例
- 统一整理命名，让内存版和 SQLite 版一一对应

命名整理要求：

- 将当前 `LearningEventRepository` 明确为内存实现命名，例如 `InMemoryLearningEventRepository`
- 若需要兼容旧导入路径，可临时保留别名，但新代码和新测试统一使用显式命名

### Phase 3: Dependency Injection Switching

- 为 `DependencyContainer` 增加存储模式配置
- 默认切换到 SQLite
- 保留内存模式给单测或临时调试

### Phase 4: Recovery

- 实现 `RunRecoveryService`
- 实现启动恢复驱动器
- 启动时执行恢复并显式恢复队列推进
- 增加恢复摘要日志

### Phase 5: Verification

- 仓储契约测试
- 恢复测试
- 现有 run/task 相关回归测试

## Test Strategy

### Repository Contract Tests

仓储测试不能继续按“实现一套、SQLite 再复制一套”的方式扩散，而要改成契约测试。

建议结构：

- 抽象一组 repository contract tests
- 通过 factory 分别实例化：
  - 内存实现
  - SQLite 实现
- 对两套实现运行同一组断言

这样可以防止切换存储实现后行为漂移。

契约测试重点覆盖：

- `run` 保存与读取完整字段
- `idempotency_key` 查找
- run 列表按最近更新时间排序
- event append 与按游标分页读取
- task dedupe、依赖过滤、runnable 查询
- retrieval snapshot 整体存取
- learning event 最近事件查询

### Recovery Tests

新增恢复测试覆盖：

1. 进程重启后 `running` task 回退为 `queued`
2. `streaming` run 在仍有待执行任务时保持非终态
3. `streaming` run 在无待执行任务时正确收敛终态
4. `cancelling` run 在任务已终态时收敛为 `cancelled`
5. 已 `cancelled` run 不再派发任务

恢复测试还必须覆盖完整启动生命周期，而不是只测独立 service：

6. 导入模块不会触发恢复或 SQLite 写入
7. app startup 才会触发恢复扫描
8. startup 后会显式驱动可恢复 run 继续执行
9. 已终态 run 在 startup 后不会被再次推进

### Lifecycle Tests

新增启动生命周期测试，锁住这次最容易退化的行为：

- `create_app()` 注册 startup 恢复逻辑，但不在 import 阶段直接执行
- `TestClient`/lifespan 启动后会运行恢复
- shutdown 不会额外改写 run/task 状态

这些测试的目标是防止未来有人把恢复逻辑重新塞回模块导入副作用中。

### Integration Regression

至少重跑以下现有测试集合：

- `tests.test_task_repository`
- `tests.test_task_queue`
- `tests.test_runs_controller`
- `tests.test_run_list_reader`
- `tests.test_orchestrator_retrieval_snapshot`
- `tests.test_followup_snapshot_refresh`
- `tests.test_learning_event_repository`
- `tests.test_retrieval_snapshot_repository`

另外新增 SQLite 模式下的集成回归：

- 以 SQLite 仓储启动 `DependencyContainer`
- 预置 `running` task + 非终态 run
- 触发 startup 恢复
- 断言 task 被修正、run 被继续驱动、终态与事件符合预期

### Storage-Mode Coverage

建议保留两层验证：

- 默认 SQLite 模式跑核心持久化测试
- 内存模式继续跑轻量单测，确认兼容边界未破坏
- startup 生命周期测试单独验证“导入不触发恢复，startup 才触发恢复”

另外补齐以下存储语义验证：

- SQLite 版 `find_duplicate()` 在 `target_card_type is None` 时仍与内存版行为一致
- SQLite 版读取对象后就地修改，不会污染下一次读取结果
- SQLite 版 run list 排序结果与内存版一致
- SQLite 版 event 游标读取顺序与内存版一致

## Error Handling

- SQLite 文件不可写时，容器初始化直接失败，不静默降级
- JSON 反序列化失败时，抛出包含主键与字段名的明确异常
- 唯一约束冲突按仓储语义处理：
  - `idempotency_key` 冲突遵循现有 run 幂等逻辑
  - task 去重冲突返回已存在任务而不是制造重复记录

## Tradeoffs

### Why SQLite, not JSON files

- SQLite 原生支持索引、约束、排序和并发读
- 恢复和去重逻辑更稳定
- 比分散 JSON 文件更适合 run/task 状态机

### Why not fully normalize `Run`

- 当前业务以 `Run` 聚合整读整写为主
- 先把复杂嵌套 JSON 持久化，能在最小行为变更下完成目标
- 真正出现查询瓶颈后再拆子表更稳

### Why keep in-memory repositories

- 单元测试速度快
- 可作为 SQLite 仓储对照实现
- 出现线上前的集成问题时更便于隔离

## Risks

1. `Run` 聚合字段较多，JSON 序列化遗漏字段会造成隐性回归
2. `TaskQueue` 的恢复与取消状态语义容易因为 SQLite 读写时机出现竞态
3. 若启动时立即恢复并触发异步调度，需要避免和首个外部请求并发写入产生冲突

缓解方式：

- 用契约测试锁住领域模型 round-trip
- 恢复逻辑集中在单独服务中，不分散到多个模块
- 启动恢复只做状态修正，不主动重放旧业务步骤

## Acceptance Criteria

满足以下条件即可认为本次设计完成目标：

1. 默认配置下，run 相关 5 类状态对象写入 SQLite
2. 服务重启后，已创建但未完成的 run 仍可读取
3. 重启后，原 `running` 任务会被修正并重新进入可调度状态
4. 已完成、失败、取消的 run 不会被错误重放
5. 现有 run/task 主链路测试在 SQLite 模式下通过
6. 内存模式仍可用于现有轻量测试和开发调试
