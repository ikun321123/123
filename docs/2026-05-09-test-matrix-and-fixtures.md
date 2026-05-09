# 数据结构学习包测试矩阵与 Fixture 目录结构

日期：2026-05-09
状态：READY
用途：

- 把“端到端编排回放测试”为主轴的测试策略落成可执行结构
- 统一 fixture 组织方式
- 对齐状态机、SSE、卡片 schema、检索快照和补全动作

依赖：

- `C:\Users\26719\Desktop\work\docs\2026-05-08-data-structures-rag-engineering-checklist.md`
- `C:\Users\26719\Desktop\work\docs\2026-05-09-backend-state-machine.md`
- `C:\Users\26719\Desktop\work\docs\2026-05-09-backend-api-and-sse-contract.md`
- `C:\Users\26719\Desktop\work\docs\2026-05-09-resource-card-schema.md`

## 1. 测试目标

这一版测试不是围着单个函数转，而是围着：

- 一次 `run` 的完整生命周期
- 阶段推进
- 卡片更新
- SSE 事件时间线
- 单卡失败与补全

来组织。

原则：

1. 主轴是端到端编排回放测试
2. 模型输出在主回归测试里做确定性桩化
3. 状态机、事件流和卡片结构必须同时被断言

## 2. 测试分层

建议分 4 层：

```text
E2E Replay Tests
Integration Tests
Contract Tests
Unit Tests
```

优先级从高到低：

1. `E2E Replay Tests`
2. `Integration Tests`
3. `Contract Tests`
4. `Unit Tests`

## 3. 目录建议

建议测试目录：

```text
tests/
  e2e/
    replay/
    regression/
  integration/
    api/
    orchestration/
    streaming/
    repositories/
  contract/
    api/
    sse/
    retrieval/
    cards/
  unit/
    domain/
    application/
    orchestration/
    utilities/
  fixtures/
    runs/
    learner_profiles/
    retrieval_snapshots/
    learning_plans/
    cards/
    sse/
    model_outputs/
    scenarios/
```

## 4. Fixture 总原则

fixture 不是临时样例文件，而是主回归资产。

必须满足：

- 可读
- 可复用
- 可版本化
- 可和状态机对应

不要做：

- 一堆匿名 JSON
- 一个 fixture 同时承担 5 个场景
- 模型桩和真实快照混在一起

## 5. Fixture 分类

## 5.1 `fixtures/runs/`

放：

- `RunState` 初始态
- 关键中间态
- 完成态
- 部分完成态
- 失败态
- 取消态

建议文件：

```text
fixtures/runs/
  run_pending.json
  run_streaming_stage1.json
  run_completed.json
  run_partial_completed.json
  run_failed_profile.json
  run_cancelled.json
```

## 5.2 `fixtures/learner_profiles/`

放：

- 画像分析稳定输出

建议文件：

```text
fixtures/learner_profiles/
  tree_graph_final_exam.json
  sorting_interview_focus.json
  mixed_foundation_repair.json
```

## 5.3 `fixtures/retrieval_snapshots/`

放：

- 冻结知识快照

建议文件：

```text
fixtures/retrieval_snapshots/
  snapshot_tree_graph_v1.json
  snapshot_sorting_v1.json
```

每份快照至少包含：

- `snapshot_id`
- `knowledge_version`
- `retrieved_unit_ids`
- `retrieved_units_with_score`
- `filters_applied`

## 5.4 `fixtures/learning_plans/`

放：

- `LearningPlanSkeleton`

建议文件：

```text
fixtures/learning_plans/
  plan_tree_graph_foundation.json
  plan_sorting_practice.json
```

## 5.5 `fixtures/cards/`

放：

- 单卡完整样例
- 单卡失败样例
- 单卡补全后样例

建议文件：

```text
fixtures/cards/
  concept_explainer_ready.json
  knowledge_map_ready.json
  practice_set_ready.json
  code_demo_failed.json
  code_demo_regenerated.json
  learning_path_ready.json
```

## 5.6 `fixtures/sse/`

放：

- SSE 事件序列

建议文件：

```text
fixtures/sse/
  happy_path_stream.jsonl
  partial_failure_stream.jsonl
  regenerate_card_stream.jsonl
  cancel_run_stream.jsonl
```

推荐 `jsonl`，一行一个事件，最适合时间线回放。

## 5.7 `fixtures/model_outputs/`

放：

- 模型桩输出

建议文件：

```text
fixtures/model_outputs/
  profile_agent_tree_graph.json
  planning_agent_stage_plan.json
  generator_explainer_tree_stage1.json
  generator_practice_tree_stage1.json
  generator_code_timeout_error.json
```

## 5.8 `fixtures/scenarios/`

放：

- 完整场景定义

建议文件：

```text
fixtures/scenarios/
  happy_path_tree_graph.json
  partial_failure_code_demo.json
  regenerate_single_card.json
  cancel_mid_generation.json
  idempotent_double_submit.json
```

每个 scenario 文件负责把其他 fixture 串起来。

## 6. 场景矩阵

第一版必须覆盖这些主场景。

## 6.1 Happy Path

场景名：

- `happy_path_tree_graph`

断言：

- `run: pending -> streaming -> completed`
- 学习路径生成成功
- 5 类卡片状态全部为 `ready`
- SSE 事件顺序正确

## 6.2 Partial Failure

场景名：

- `partial_failure_code_demo`

断言：

- 讲解卡、练习题、学习路径为 `ready`
- `code_demo` 为 `failed`
- `run.status = partial_completed`
- 前端仍能渲染主舞台

## 6.3 Regenerate Single Card

场景名：

- `regenerate_single_card`

断言：

- 失败卡 `failed -> streaming -> ready`
- 其他卡状态不变
- `run: partial_completed -> streaming -> completed`
- 有 `retry_started` 和 `retry_completed` 事件

## 6.4 Cancel Mid Generation

场景名：

- `cancel_mid_generation`

断言：

- `run: streaming -> cancelling -> cancelled`
- 未完成卡不再推进
- SSE 发出取消事件

## 6.5 Idempotent Double Submit

场景名：

- `idempotent_double_submit`

断言：

- 两次创建请求返回同一个 `run_id`
- 不出现第二条主任务链
- 事件流只出现一次 `run_created`

## 6.6 Retrieval Failure

场景名：

- `retrieval_failure`

断言：

- `retrieval_stage = failed`
- `run.status = failed`
- 不进入卡片生成阶段

## 6.7 Planning Failure

场景名：

- `planning_failure`

断言：

- `planning_stage = failed`
- `run.status = failed`
- 无卡片生成事件

## 6.8 SSE Reconnect Recovery

场景名：

- `sse_reconnect_recovery`

断言：

- 前端断线后通过 `GET /api/runs/{run_id}` 恢复状态
- 恢复后与当前 `RunState` 一致

## 7. E2E Replay 测试结构

建议每个 replay 测试都按这个模板走：

1. 加载 scenario fixture
2. 加载请求输入 fixture
3. 加载模型桩输出 fixture
4. 执行完整编排
5. 收集最终 `RunState`
6. 收集 `RunEvent` 列表
7. 收集 `SSE` 输出序列
8. 断言：
   - 状态机迁移正确
   - 事件序列正确
   - 卡片状态正确
   - 快照引用正确

## 8. Replay 测试文件建议

```text
tests/e2e/replay/
  test_run_happy_path
  test_run_partial_failure
  test_run_regenerate_card
  test_run_cancel_midway
  test_run_idempotent_submit
  test_run_retrieval_failure
  test_run_planning_failure
```

## 9. 集成测试建议

## 9.1 API Integration

```text
tests/integration/api/
  test_create_run
  test_get_run_snapshot
  test_list_run_events
  test_regenerate_card
  test_cancel_run
  test_followup_submit
```

重点断言：

- HTTP 语义
- 状态码
- 返回结构与 contract 对齐

## 9.2 Orchestration Integration

```text
tests/integration/orchestration/
  test_orchestrator_stage_progress
  test_orchestrator_partial_completion
  test_orchestrator_cancel_propagation
```

## 9.3 Streaming Integration

```text
tests/integration/streaming/
  test_sse_happy_path_order
  test_sse_card_failed_event
  test_sse_retry_event_order
```

## 9.4 Repository Integration

```text
tests/integration/repositories/
  test_run_repository_roundtrip
  test_event_repository_append_order
  test_card_repository_stage_query
```

## 10. Contract 测试建议

## 10.1 API Contract

```text
tests/contract/api/
  test_create_run_contract
  test_get_run_contract
  test_regenerate_card_contract
```

重点断言：

- 字段存在
- 枚举合法
- 类型一致

## 10.2 SSE Contract

```text
tests/contract/sse/
  test_run_status_event_contract
  test_card_ready_event_contract
  test_card_failed_event_contract
```

## 10.3 Retrieval Contract

```text
tests/contract/retrieval/
  test_snapshot_shape
  test_snapshot_version_presence
```

## 10.4 Card Contract

```text
tests/contract/cards/
  test_all_cards_have_common_shell
  test_explainer_body_shape
  test_practice_body_shape
  test_code_demo_body_shape
```

## 11. Unit 测试建议

Unit 测试只补系统内规则，不替代 replay。

建议优先：

- `IdempotencyPolicy`
- `RetryPolicy`
- `StageTransitionGuard`
- `RunTransitionGuard`
- `CitationPolicy`
- `EventSerializer`

## 12. 命名建议

统一命名格式：

- fixture：`<scenario>_<scope>.json`
- replay：`test_run_<scenario>`
- contract：`test_<resource>_contract`

不要出现：

- `final_test_v2`
- `new_snapshot_ok`
- `temp_card_case`

## 13. 断言优先级

每个主场景优先断言：

1. `Run.status`
2. 阶段状态
3. 关键卡状态
4. 事件顺序
5. `SSE` 顺序
6. 引用快照一致性

不要只断言“接口返回 200”。

## 14. 最值得固定的 3 组 fixture

如果一开始只能做少量 fixture，优先做：

1. `happy_path_tree_graph`
2. `partial_failure_code_demo`
3. `regenerate_single_card`

因为这 3 组已经覆盖了：

- 主链成功
- 局部失败
- 局部补全

## 15. 第一版最该避免的坏味道

- 只有单测，没有 replay
- fixture 全靠测试里临时拼对象
- SSE 只做快照对比，不测顺序
- partial failure 不测
- regenerate_card 不测
- run 状态和事件只测一个，不测另一个

## 16. 推荐实现顺序

### 第 1 步

先建：

- `fixtures/scenarios/`
- `fixtures/sse/`
- `fixtures/runs/`

### 第 2 步

先写 3 个主 replay：

- `happy_path_tree_graph`
- `partial_failure_code_demo`
- `regenerate_single_card`

### 第 3 步

再补 API 和 SSE contract 测试。

### 第 4 步

最后补 unit 测试和更多边界场景。

## 17. 下一步建议

这份测试矩阵定完后，最自然的下一步有两个：

1. 反推检索服务模块结构
2. 开始真正搭项目目录骨架

如果只能先做一个，建议先做：

- 项目目录骨架

因为现在产品、设计、协议、状态机、测试版图都已经足够稳定，适合进入真正的代码落地阶段。

