# 数据结构学习包主后端状态机

日期：2026-05-09
状态：READY
用途：

- 定义 `run` 生命周期
- 定义阶段推进规则
- 定义单卡失败/补全/取消/超时在状态层的语义
- 作为 `RunState`、`RunEvent`、`SSE` 和编排器的一致依据

依赖：

- `C:\Users\26719\Desktop\work\docs\2026-05-08-data-structures-rag-engineering-checklist.md`
- `C:\Users\26719\Desktop\work\docs\2026-05-09-backend-api-and-sse-contract.md`
- `C:\Users\26719\Desktop\work\docs\2026-05-09-backend-module-structure.md`
- `C:\Users\26719\Desktop\work\docs\2026-05-09-resource-card-schema.md`

## 1. 目标

这份状态机文档解决 4 个问题：

1. 一个 `run` 从创建到完成到底会经历哪些状态
2. 学习阶段如何推进，哪些阶段必须先完成
3. 单卡失败时整次 `run` 怎么看待
4. 取消、超时、补全动作如何不互相打架

原则很简单：

- `run` 状态必须少而清楚
- 阶段状态必须可追踪
- 卡片状态必须局部化
- 事件时间线必须能解释状态变化

## 2. 状态分层

这一版建议把状态分成 3 层：

```text
Run-level state
  -> Stage-level state
    -> Card-level state
```

不要把三层混成一个大状态枚举。

## 3. Run 层状态

## 3.1 固定枚举

`Run.status` 建议固定为：

- `pending`
- `streaming`
- `completed`
- `partial_completed`
- `failed`
- `cancelling`
- `cancelled`

## 3.2 含义

### `pending`

含义：

- `run` 已创建
- 编排任务已受理
- 还没进入有效产出阶段

### `streaming`

含义：

- 至少有一个阶段或卡片正在推进
- 前端可以开始接收关键状态或卡片更新

### `completed`

含义：

- 学习路径已生成
- 必需卡片全部处于 `ready`
- 没有未解决致命错误

### `partial_completed`

含义：

- 主路径已成立
- 但有部分非致命卡片未完成或失败
- 前端仍可把整份学习包视为可用

适用前提：

- 讲解卡和练习题这些核心卡已就绪
- 局部失败不会推翻整份学习包

### `failed`

含义：

- 关键阶段失败，无法形成可用学习包

例如：

- 画像分析失败
- 检索快照冻结失败
- 学习骨架生成失败

### `cancelling`

含义：

- 已收到取消请求
- 正在终止未完成任务

### `cancelled`

含义：

- run 明确结束
- 不再推进后续阶段

## 4. Stage 层状态

## 4.1 阶段定义

建议固定 5 个逻辑阶段：

1. `profile_stage`
2. `retrieval_stage`
3. `planning_stage`
4. `card_generation_stage`
5. `quality_stage`

说明：

- 前端看到的学习阶段和后端编排阶段不是一回事
- 这里定义的是后端执行阶段

## 4.2 阶段状态枚举

每个阶段建议固定：

- `pending`
- `running`
- `completed`
- `partial`
- `failed`
- `skipped`
- `cancelled`

## 4.3 各阶段成功条件

### `profile_stage`

成功条件：

- `LearnerProfile` 生成成功
- 至少包含最小必需字段

### `retrieval_stage`

成功条件：

- 检索服务返回候选知识单元
- 成功冻结 `RetrievalSnapshot`
- 快照带有 `knowledge_version`

### `planning_stage`

成功条件：

- `LearningPlanSkeleton` 生成成功
- 至少有 1 个阶段
- 至少有当前阶段

### `card_generation_stage`

成功条件：

- 必需卡片全部就绪

可部分成功条件：

- 主卡与行动卡就绪
- 强辅助卡或落地卡有失败但可补全

### `quality_stage`

成功条件：

- 核心一致性检查通过
- 引用要求满足最小门槛

## 5. Card 层状态

## 5.1 枚举

沿用卡片 schema：

- `pending`
- `streaming`
- `ready`
- `partial`
- `failed`

## 5.2 含义

### `pending`

- 卡片已被规划
- 还未开始生成

### `streaming`

- 卡片生成中
- 或卡片补全中

### `ready`

- 卡片内容完整可展示

### `partial`

- 卡片主体可展示
- 但某些可选部分缺失

### `failed`

- 当前这张卡不可用
- 允许局部补全

## 6. Run 主状态机

建议主状态机如下：

```text
pending
  -> streaming
  -> completed

pending
  -> streaming
  -> partial_completed

pending
  -> failed

pending
  -> cancelling
  -> cancelled

streaming
  -> cancelling
  -> cancelled

partial_completed
  -> streaming
  -> completed
```

## 7. 状态迁移规则

## 7.1 创建 run

```text
none -> pending
```

条件：

- 幂等检查通过或复用旧 `run`
- 已写入初始 `RunState`
- 已写入 `run_created` 事件

## 7.2 开始执行

```text
pending -> streaming
```

触发条件：

- 任一执行阶段进入 `running`

## 7.3 正常完成

```text
streaming -> completed
```

触发条件：

- `profile_stage = completed`
- `retrieval_stage = completed`
- `planning_stage = completed`
- `card_generation_stage = completed`
- `quality_stage = completed`

## 7.4 部分完成

```text
streaming -> partial_completed
```

触发条件：

- 学习路径已成立
- 主卡和行动卡已就绪
- 至少有 1 张非关键卡失败或缺失

建议第一版将这些视为关键卡：

- `concept_explainer`
- `practice_set`
- `learning_path`

建议第一版将这些视为非关键卡：

- `knowledge_map`
- `code_demo`

## 7.5 致命失败

```text
pending/streaming -> failed
```

触发条件：

- `profile_stage = failed`
- `retrieval_stage = failed`
- `planning_stage = failed`
- `learning_path` 生成失败
- 所有核心卡都不可用

## 7.6 用户取消

```text
pending/streaming/partial_completed -> cancelling -> cancelled
```

说明：

- `cancelling` 是过渡态
- 一旦所有未完成子任务被终止，进入 `cancelled`

## 7.7 局部补全成功

```text
partial_completed -> streaming -> completed
```

触发条件：

- 用户补全失败卡
- 非关键卡修复完成
- 全部必要条件满足

## 8. 阶段推进规则

## 8.1 顺序约束

固定顺序：

```text
profile_stage
  -> retrieval_stage
    -> planning_stage
      -> card_generation_stage
        -> quality_stage
```

不要跨阶段乱跑。

## 8.2 并行约束

允许并行的只有：

- `card_generation_stage` 内部的卡片生成任务

不允许并行的：

- `profile_stage` 和 `retrieval_stage`
- `retrieval_stage` 和 `planning_stage`

## 8.3 补全任务约束

单卡补全不应重开整条主链。

它只能：

- 读取已冻结 `RetrievalSnapshot`
- 读取现有 `LearningPlanSkeleton`
- 重跑目标卡的生成逻辑
- 重跑必要的局部质量校验

## 9. 事件与状态对照

每次关键状态变化都应该有对应事件。

### Run 级

- `run_created`
- `run_completed`
- `run_failed`
- `run_cancelled`

### 阶段级

- `profile_started`
- `profile_ready`
- `retrieval_started`
- `retrieval_snapshot_frozen`
- `plan_started`
- `plan_ready`

### 卡片级

- `card_started`
- `card_ready`
- `card_failed`
- `retry_started`
- `retry_completed`

## 10. 前端语义映射

后端状态不要直接原封不动暴露成 UI 文案。

建议前端语义映射：

- `pending`
  - “正在创建学习包”

- `streaming`
  - “正在为你整理学习内容”

- `completed`
  - “整份学习包已准备好”

- `partial_completed`
  - “主体内容已准备好，部分内容可继续补全”

- `failed`
  - “这次生成没有成功完成”

- `cancelling`
  - “正在停止本次生成”

- `cancelled`
  - “本次生成已取消”

## 11. 超时语义

## 11.1 阶段超时

阶段超时后：

- 该阶段转 `failed`
- 写入对应失败事件

如果该阶段是关键阶段：

- `run -> failed`

如果该阶段属于单卡生成：

- 对应卡片 `failed`
- `run` 可能进入 `partial_completed`

## 11.2 整次 run 超时

整次 `run` 超时后：

- 进入 `cancelling`
- 清理未完成子任务
- 最终转 `failed` 或 `partial_completed`

判定规则：

- 如果主体学习包未成立，转 `failed`
- 如果主体已成立但有残缺，转 `partial_completed`

## 12. 幂等与重复请求语义

同幂等键重复请求：

- 不创建新状态机实例
- 返回已有 `run`

不要出现：

- 两个 `run` 竞争写同一组卡片

## 13. 单卡补全状态机

建议单卡补全子状态机如下：

```text
failed
  -> streaming
  -> ready

failed
  -> streaming
  -> failed
```

说明：

- 补全动作只改变目标卡状态
- 同时写 `retry_started` / `retry_completed` 事件
- 不重置其他卡状态

## 14. 状态机实现建议

## 14.1 不要只靠 if/else 散写

建议至少抽出：

- `RunTransitionGuard`
- `StageTransitionGuard`
- `CardTransitionGuard`

来集中校验哪些转移合法。

## 14.2 写状态前先过 guard

推荐顺序：

1. 校验转移是否合法
2. 更新状态
3. 追加事件
4. 推送 `SSE`

不要先推 `SSE` 再落状态。

## 14.3 状态与事件必须能回放

任意时刻都应能根据：

- 当前 `RunState`
- 历史 `RunEvent`

解释系统为什么来到这里。

## 15. 第一版最该避免的坏味道

- 用一个 `status = processing` 包打天下
- 单卡失败直接把整次 `run` 判死
- 用户取消后卡片还继续生成
- `partial_completed` 和 `completed` 没有明确边界
- 补全动作重新跑整条主链

## 16. 推荐实现顺序

### 第 1 步

先实现 `Run.status` 的合法迁移表

### 第 2 步

再实现阶段状态推进规则

### 第 3 步

再实现单卡补全状态机

### 第 4 步

最后把超时、取消和 `SSE` 事件挂进去

## 17. 下一步建议

这份状态机定完后，最自然的下一步有两个：

1. 反推检索服务模块结构
2. 反推测试矩阵与 fixture 目录结构

如果只能先做一个，建议先做：

- 测试矩阵与 fixture 目录结构

因为你前面已经决定“端到端编排回放测试”是主轴，而状态机一旦定下来，测试就可以直接围着它展开。

