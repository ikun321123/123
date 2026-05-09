# 数据结构学习包主后端模块结构

日期：2026-05-09
状态：READY
用途：

- 把后端 API 与异步任务流落成可实现的服务分层
- 明确主后端内部模块边界
- 避免把所有逻辑塞进一个编排大类或一个控制器

依赖：

- `C:\Users\26719\Desktop\work\docs\2026-05-09-backend-api-and-sse-contract.md`
- `C:\Users\26719\Desktop\work\docs\2026-05-08-data-structures-rag-engineering-checklist.md`
- `C:\Users\26719\Desktop\work\docs\2026-05-09-resource-card-schema.md`

## 1. 目标

主后端不是知识库本身，也不是前端，它是这套系统的：

- 任务入口
- 状态真相源
- 异步编排器
- 事件分发器

它必须把这几件事做好：

1. 创建和恢复 `run`
2. 管理统一 `RunState`
3. 冻结 `RetrievalSnapshot`
4. 编排学习骨架与资源生成
5. 把关键状态通过 `SSE` 推给前端

## 2. 顶层分层

建议主后端分成 6 层：

```text
API Layer
  -> Application Layer
    -> Orchestration Layer
      -> Domain Layer
        -> Infrastructure Layer
          -> Streaming Layer
```

这不是教条式分层，而是为了防止下面这些问题：

- 控制器里直接写业务逻辑
- 编排器里直接拼 SQL/存储调用
- 事件推送和状态持久化耦死
- 卡片生成逻辑散落在多个入口

## 3. 推荐目录骨架

如果以后用 Python 或 Node，都建议保持类似责任边界：

```text
backend/
  app/
    api/
      runs_controller
      cards_controller
      followups_controller
      sse_controller
    application/
      create_run_service
      get_run_snapshot_service
      list_run_events_service
      regenerate_card_service
      cancel_run_service
      submit_followup_service
    orchestration/
      run_orchestrator
      stage_scheduler
      card_generation_coordinator
      timeout_manager
      cancellation_manager
    domain/
      models/
        run
        run_event
        retrieval_snapshot
        learning_plan_skeleton
        resource_card
      policies/
        idempotency_policy
        stage_progress_policy
        retry_policy
        citation_policy
      factories/
        run_factory
        card_factory
    integrations/
      retrieval_client
      profile_agent_client
      planning_agent_client
      generation_agent_client
      quality_agent_client
    persistence/
      run_repository
      event_repository
      snapshot_repository
      card_repository
    streaming/
      sse_publisher
      event_serializer
      connection_registry
```

## 4. API Layer

## 4.1 职责

只负责：

- 接收 HTTP 请求
- 解析参数
- 调用 application service
- 返回 HTTP 响应

不要在这里做：

- 任务编排
- 卡片生成
- 状态机推进

## 4.2 控制器建议

### `runs_controller`

负责：

- `POST /api/runs`
- `GET /api/runs/{run_id}`
- `GET /api/runs/{run_id}/events`
- `POST /api/runs/{run_id}/cancel`

### `cards_controller`

负责：

- `POST /api/runs/{run_id}/cards/{card_id}/regenerate`

### `followups_controller`

负责：

- `POST /api/runs/{run_id}/followups`

### `sse_controller`

负责：

- `GET /api/runs/{run_id}/stream`

## 5. Application Layer

这一层负责“一个用例做什么”，不是“系统内部怎么编排”。

## 5.1 `CreateRunService`

职责：

- 检查幂等键
- 创建 `run`
- 初始化 `RunState`
- 触发异步编排

输入：

- `CreateRunCommand`

输出：

- `CreateRunResult`

## 5.2 `GetRunSnapshotService`

职责：

- 组装给前端的完整 `run` 快照
- 读取 `RunState`、学习路径、卡片摘要、关键事件摘要

## 5.3 `ListRunEventsService`

职责：

- 查询 `RunEvent`
- 支持按 `after_event_id` 增量拉取

## 5.4 `RegenerateCardService`

职责：

- 校验卡片是否可补全
- 记录补全请求事件
- 交给编排层重新调度单卡

## 5.5 `CancelRunService`

职责：

- 改写 `run` 的取消状态
- 触发编排层取消后续任务

## 5.6 `SubmitFollowupService`

职责：

- 接收左侧追问
- 判断是继续补全当前学习包，还是创建新的阶段性补充任务

## 6. Orchestration Layer

这一层是主后端的核心，但不要做成一个万能大类。

## 6.1 `RunOrchestrator`

职责：

- 驱动主任务生命周期

建议只关心大阶段：

1. 画像分析
2. 检索与快照冻结
3. 学习骨架生成
4. 卡片并行生成
5. 质量校验
6. 收尾完成

不要在这里写每张卡的细节生成逻辑。

## 6.2 `StageScheduler`

职责：

- 控制阶段推进顺序
- 处理“先规划，再并行卡片生成”
- 写入阶段级 `RunEvent`

## 6.3 `CardGenerationCoordinator`

职责：

- 管理 5 类卡片生成任务
- 并行调度卡片生成
- 收集单卡完成/失败结果
- 保证单卡失败不污染其他卡

建议它只负责卡片层，不负责 run 级状态机。

## 6.4 `TimeoutManager`

职责：

- 管理阶段超时和整次 `run` 超时
- 统一生成超时相关事件

## 6.5 `CancellationManager`

职责：

- 响应用户取消
- 响应 run 替代旧 run 的取消策略
- 确保取消语义能向下传播到卡片级任务

## 7. Domain Layer

## 7.1 核心模型

### `Run`

职责：

- 表达任务本身的生命周期

关键状态：

- `pending`
- `streaming`
- `completed`
- `failed`
- `cancelling`
- `cancelled`

### `RunEvent`

职责：

- 表达事件时间线

### `RetrievalSnapshot`

职责：

- 固定本次 `run` 使用的知识依据

### `LearningPlanSkeleton`

职责：

- 表达阶段结构与学习路径

### `ResourceCard`

职责：

- 表达单张资源卡内容与状态

## 7.2 Policy 建议

### `IdempotencyPolicy`

负责：

- 同幂等键重复请求如何复用已有 `run`

### `StageProgressPolicy`

负责：

- 当前阶段如何推进到下一阶段

### `RetryPolicy`

负责：

- 哪些卡片可补全
- 补全次数限制
- 失败后是否允许重入

### `CitationPolicy`

负责：

- 卡片是否满足最小引用要求

## 8. Integrations Layer

这一层只负责和外部能力对接，不负责决定业务顺序。

## 8.1 `RetrievalClient`

负责：

- 调用独立检索服务
- 发起混合检索
- 拿回候选知识单元和版本信息

## 8.2 `ProfileAgentClient`

负责：

- 输入学生自然语言
- 输出 `LearnerProfile`

## 8.3 `PlanningAgentClient`

负责：

- 输入画像 + 检索快照
- 输出 `LearningPlanSkeleton`

## 8.4 `GenerationAgentClient`

负责：

- 输入阶段、卡片类型、快照、学习骨架
- 输出单张 `ResourceCard.body`

## 8.5 `QualityAgentClient`

负责：

- 检查卡片一致性
- 检查是否遗漏关键知识点
- 检查卡片是否满足引用要求

## 9. Persistence Layer

这里不要追求一次性做很复杂的 ORM 结构，先把责任界面定清。

## 9.1 `RunRepository`

负责：

- 保存和读取 `Run`

## 9.2 `EventRepository`

负责：

- 追加 `RunEvent`
- 按时间或游标读取事件

## 9.3 `SnapshotRepository`

负责：

- 保存和读取 `RetrievalSnapshot`

## 9.4 `CardRepository`

负责：

- 保存和读取 `ResourceCard`
- 支持按 `stage_id` 查询

## 10. Streaming Layer

这是第一版非常值得单独分层的地方，不要直接在控制器里裸写 `SSE`。

## 10.1 `SsePublisher`

职责：

- 把关键状态转成 `SSE` 事件
- 推给对应 `run` 的订阅者

## 10.2 `EventSerializer`

职责：

- 把领域事件和卡片对象序列化为前端能消费的 `SSE` payload

## 10.3 `ConnectionRegistry`

职责：

- 记录当前哪些前端连接在订阅哪些 `run`
- 支持断开清理

## 11. 模块交互主链路

建议按下面这条链理解主后端：

```text
RunsController
  -> CreateRunService
    -> RunRepository / IdempotencyPolicy
    -> RunOrchestrator
      -> ProfileAgentClient
      -> RetrievalClient
      -> SnapshotRepository
      -> PlanningAgentClient
      -> CardGenerationCoordinator
        -> GenerationAgentClient
        -> CardRepository
      -> QualityAgentClient
      -> EventRepository
      -> SsePublisher
```

## 12. 单卡补全链路

```text
CardsController
  -> RegenerateCardService
    -> CardRepository
    -> RetryPolicy
    -> CardGenerationCoordinator
      -> GenerationAgentClient
      -> CardRepository
      -> EventRepository
      -> SsePublisher
```

## 13. 取消链路

```text
RunsController
  -> CancelRunService
    -> RunRepository
    -> CancellationManager
      -> EventRepository
      -> SsePublisher
```

## 14. 第一版最该避免的坏味道

### 14.1 大一统 `RunService`

不要把：

- 创建任务
- 编排阶段
- 推事件
- 生成卡片
- 取消任务

全塞进一个类。

### 14.2 控制器直接调用外部 agent

不要让控制器直接：

- 调检索服务
- 调生成 agent
- 写事件

### 14.3 `SSE` 和状态写入耦死

先写状态，再推事件。  
不要为了实时推送而让 `SSE` 成为唯一真相来源。

### 14.4 卡片逻辑散落

单卡补全和主流程卡片生成必须走同一条生成协调逻辑，不要写两套。

## 15. 第一版最推荐的实现优先级

### 第 1 步

先搭：

- `RunRepository`
- `EventRepository`
- `CardRepository`
- `SsePublisher`

### 第 2 步

再搭：

- `CreateRunService`
- `GetRunSnapshotService`
- `RunOrchestrator`

### 第 3 步

再搭：

- `RetrievalClient`
- `PlanningAgentClient`
- `GenerationAgentClient`

### 第 4 步

最后补：

- `RegenerateCardService`
- `CancelRunService`
- `SubmitFollowupService`
- `TimeoutManager`
- `CancellationManager`

## 16. 下一步建议

这份模块结构定完后，最自然的下一步有两个：

1. 反推主后端状态机
2. 反推检索服务模块结构

如果只能先做一个，建议先做：

- 主后端状态机

因为你前面已经明确要统一 `run` 状态、阶段事件和单卡补全，状态机一旦不清楚，其他模块会很快漂。

