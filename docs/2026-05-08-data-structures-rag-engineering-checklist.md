# 数据结构 RAG 多智能体系统工程清单

日期：2026-05-08
来源：`/office-hours` 已批准设计稿 + `/plan-eng-review` 工程审查结论
状态：READY

## 1. 第一版范围

### 目标

做出一个可运行、可演示、可解释的最小版本：

- 学生用自然语言输入数据结构薄弱点与目标
- 系统创建一个异步 `run`
- 检索服务冻结本次 `run` 的知识快照
- 编排器先生成统一学习骨架
- 5 类资源并行生成并逐步回传前端
- 前端通过 `SSE` 流式展示阶段状态和资源卡片

### 首批主题

第一版只覆盖 3 个主题：

1. 树
2. 图
3. 排序

### 固定资源类型

1. 讲解卡
2. 知识图
3. 练习题
4. 代码演示
5. 学习路径

## 2. 必须先定的数据模型

第一优先级不是写接口，而是先把中心 schema 定下来。

### 2.1 `LearnerProfile`

至少包含：

- `weak_topics`
- `goal_type`
- `goal_depth`
- `time_budget`
- `preferred_resource_style`
- `prior_knowledge`
- `common_mistake_signals`

### 2.2 `RetrievalSnapshot`

至少包含：

- `snapshot_id`
- `run_id`
- `topic_scope`
- `query_terms`
- `retrieved_unit_ids`
- `retrieved_units_with_score`
- `filters_applied`
- `knowledge_version`
- `created_at`

### 2.3 `LearningPlanSkeleton`

至少包含：

- `run_id`
- `target_topics`
- `ordered_concepts`
- `prerequisites`
- `difficulty_progression`
- `time_slices`
- `resource_generation_brief`

### 2.4 `ResourceCard`

统一外壳字段：

- `card_id`
- `run_id`
- `card_type`
- `title`
- `status`
- `citations`
- `source_snapshot_ids`
- `retryable`
- `error`
- `body`

`body` 按类型拆：

- `concept_explainer_body`
- `knowledge_map_body`
- `quiz_body`
- `code_demo_body`
- `learning_path_body`

### 2.5 `RunState`

至少包含：

- `run_id`
- `idempotency_key`
- `status`
- `current_stage`
- `learner_profile`
- `retrieval_snapshot_id`
- `learning_plan_skeleton_id`
- `card_statuses`
- `started_at`
- `updated_at`
- `timeout_budget`
- `cancel_state`

### 2.6 `RunEvent`

至少包含：

- `event_id`
- `run_id`
- `event_type`
- `stage`
- `payload`
- `created_at`

建议先覆盖这些事件：

- `run_created`
- `profile_started`
- `profile_ready`
- `retrieval_started`
- `retrieval_snapshot_frozen`
- `plan_started`
- `plan_ready`
- `card_started`
- `card_ready`
- `card_failed`
- `retry_started`
- `retry_completed`
- `run_completed`
- `run_failed`
- `run_cancelled`

## 3. 服务边界

### 3.1 主后端

负责：

- 接收前端请求
- 创建 `run`
- 幂等控制
- 编排异步任务流
- 持久化 `RunState` 与 `RunEvent`
- 提供 `SSE`
- 处理局部重试与取消

### 3.2 独立检索服务

负责：

- 管理原子教学单元索引
- 混合检索
- 返回候选知识单元与分数
- 支持快照冻结所需的知识版本信息

### 3.3 生成与校验阶段

建议逻辑分层，不急着物理拆太多服务。

内部角色：

- 画像分析
- 资源规划
- 资源生成
- 质量校验

## 4. 异步主链路

建议先把下面这条链完整打通：

```text
前端提交输入
  -> 创建 run
  -> 幂等检查
  -> 画像分析
  -> 检索服务召回
  -> 冻结 RetrievalSnapshot
  -> 生成 LearningPlanSkeleton
  -> 并行生成 5 类 ResourceCard
  -> 质量校验
  -> run 完成
  -> SSE 持续推送事件与卡片状态
```

## 5. 检索层落地要求

### 5.1 知识库切片规则

每个原子教学单元至少带这些元数据：

- `topic`
- `concept`
- `difficulty`
- `resource_type`
- `misconceptions`
- `prerequisites`
- `example_ref`
- `code_ref`
- `version`

### 5.2 检索策略

必须是混合检索：

- 向量召回
- 元数据过滤
- 元数据加权

优先考虑过滤字段：

- `topic`
- `difficulty`
- `resource_type`
- `prerequisites`

### 5.3 快照规则

一次 `run` 检索完成后：

- 固定候选知识单元集合
- 固定排序结果
- 固定知识版本
- 后续卡片生成和局部重试都只能引用这份快照

## 6. 前端落地要求

### 6.1 页面形态

聊天式单页，至少有两块：

- 输入与对话区
- 学习包卡片区

### 6.2 首屏体验

不要等完整学习包。

先展示轻量阶段结果：

- 已理解薄弱点
- 已锁定主题
- 已完成检索
- 已生成学习骨架

之后再逐步落位卡片。

### 6.3 卡片能力

每张卡片必须支持：

- 独立状态显示
- 独立错误显示
- 独立引用依据展示
- 可局部重试

## 7. 稳定性护栏

### 7.1 幂等

- 创建 `run` 时必须带幂等键
- 短时间重复请求直接返回同一个 `run_id`

### 7.2 并发上限与背压

至少定义：

- 全局活跃 `run` 上限
- 单个 `run` 的卡片并发上限
- 检索服务并发上限
- 超限后的排队状态如何通过 `SSE` 告知前端

### 7.3 超时预算

至少定义：

- 画像阶段超时
- 检索阶段超时
- 规划阶段超时
- 单卡生成超时
- 整次 `run` 总超时

### 7.4 取消策略

至少支持：

- 用户主动取消整次 `run`
- 新请求替代旧请求时取消旧 `run`
- 页面离开后的后台策略明确

## 8. 测试主线

### 8.1 主轴

主轴是端到端编排回放测试，不是模块单测。

### 8.2 测试固定要素

端到端回放测试必须固定：

- 输入文本
- 冻结检索快照
- 学习骨架
- 模型桩输出
- 预期 `RunEvent` 顺序
- 预期卡片状态变化

### 8.3 必测场景

1. 全成功
2. 单卡失败
3. 单卡超时
4. 单卡局部重试成功
5. 重试后不污染其他卡片
6. 幂等请求返回同一个 `run_id`
7. 取消后子任务停止
8. `SSE` 事件顺序与最终 `RunState` 一致

### 8.4 模型测试策略

- 主回归测试：模型桩化
- 少量烟雾测试：接真实模型

## 9. 可观测性

不要只存最终状态，必须同时存：

- `RunState`
- `RunEvent`

排障时至少要能回答：

1. 这次 `run` 卡在哪个阶段
2. 检索快照是否成功冻结
3. 哪张卡片失败
4. 是否触发过重试
5. 是否触发过取消
6. SSE 是否按顺序发出了关键事件

## 10. 推荐实现顺序

### 第 1 步

先写 schema，不写页面。

产出：

- 核心对象定义
- 事件类型定义
- 状态流转规则

### 第 2 步

做独立检索服务最小版本。

产出：

- 原子教学单元样本数据
- 混合检索接口
- 检索结果结构

### 第 3 步

做主后端 `run` 创建与状态中心。

产出：

- 幂等创建
- `RunState`
- `RunEvent`
- 基础任务流

### 第 4 步

接入学习骨架生成。

产出：

- 画像分析
- 快照冻结
- 统一学习骨架

### 第 5 步

接入 5 类卡片并行生成。

产出：

- 卡片统一外壳
- 类型化内容体
- 单卡状态管理

### 第 6 步

接入前端聊天页与 `SSE`。

产出：

- 阶段状态可视化
- 卡片逐步落位
- 局部重试入口

### 第 7 步

补测试、超时、取消、并发限制、事件追踪。

产出：

- 端到端回放测试
- 背压与限流
- 阶段超时
- 取消语义
- 事件回放能力

## 11. 当前最值得马上回答的具体实现问题

如果下一轮继续推进，优先回答这 4 个：

1. 首批 3 个主题的原子教学单元 schema 具体长什么样
2. 检索服务技术选型是什么
3. 主后端技术选型是什么
4. 5 类卡片里哪一张最先实现，作为第一条打通链路

