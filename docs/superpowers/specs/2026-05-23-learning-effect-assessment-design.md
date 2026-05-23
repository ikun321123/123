# 学习效果评估与动态优化设计

日期：2026-05-23  
状态：待评审

## 目标

在现有个性化学习系统中补齐“学习效果评估（可选加分项）”能力，使系统能够基于学生的练习结果和资源反馈，完成多维度学习效果评估，并把评估结果用于后续资源推荐和学习方案优化。

本设计选择第一版范围为：

- 支持练习结果采集
- 支持资源反馈采集
- 支持最小练习提交入口
- 支持最小资源反馈入口
- 支持规则化学习效果评分
- 支持大模型生成诊断解释与调整建议
- 支持将评估结果同步到当前 run 和长期 student profile

本设计明确不包含：

- 点击、停留时长、滚动等行为埋点分析
- 自动重排整条 learning path
- 复杂知识追踪算法，如 BKT / IRT
- 班级维度、群体维度分析后台

## 设计结论

采用“规则评估 + LLM 解释增强”的中间方案。

原因：

1. 规则评分可复现、可测试，适合比赛验收与答辩说明。
2. 大模型负责解释与建议，而不是直接黑盒打分，能兼顾稳定性与 AI 展示效果。
3. 能最大化复用现有 `run`、`learner_profile`、`student_profile`、`event`、`orchestrator` 结构，降低接入成本。

## 现状与缺口

当前系统已经具备以下基础：

- `run` 级 learner profile
- student profile 存储与历史记录
- followup 驱动的 learner profile 更新
- run event stream
- run detail / profile 前端页面

当前缺口在于：

1. 没有专门记录练习结果的数据结构与接口。
2. 没有专门记录资源反馈的数据结构与接口。
3. 没有结构化 `assessment_summary`。
4. 没有把“评估结论”作为当前学习 run 的一等公民。
5. 没有把评估结果反馈到资源偏好和薄弱点更新中。

## 范围

本轮设计只覆盖一条完整闭环：

1. 学生提交练习结果
2. 学生提交资源反馈
3. 前端提供最小答题与反馈交互入口
4. 后端汇总输入并计算评估结果
5. 大模型异步生成诊断说明
6. 评估结果回写到 run，并按阈值策略同步 student profile
7. 前端展示“画像 + 评估 + 调整建议”

## 核心原则

### 1. 评分与解释分离

- 规则负责分数与风险等级
- LLM 负责自然语言诊断、原因说明和建议表达

### 2. 先做建议，不做深度自动编排

第一版只输出：

- 推荐资源类型
- 推荐难度方向
- 推荐计划调整

第一版不直接自动重排整条学习路径。

### 3. 热路径和冷路径分离

- 热路径只负责：
  - 写入事件
  - 计算规则评分
  - 回写 `run.assessment_summary`
  - 返回最新结构化评估
- 冷路径负责：
  - LLM 诊断生成
  - student profile 长期同步

第一版中，大模型诊断不得阻塞练习提交和反馈提交接口返回。

### 4. 先做 run 级闭环，再沉淀 student 级结论

- `run` 是当前评估与推荐调整的即时视图
- `student profile` 是长期偏好与薄弱点的沉淀视图

### 5. 限制输入面

只接受两类输入：

- 练习结果
- 资源反馈

避免第一版因埋点范围过大而拖慢落地。

## 架构概览

```text
Practice Attempt Submit
  -> LearningEventRepository.append(practice_answer_submitted)
  -> RecomputeAssessmentService
      -> aggregate recent practice + feedback events
      -> compute rule-based scores
      -> write run.assessment_summary
      -> enqueue diagnosis refresh
      -> maybe sync learner_profile / student_profile
  -> return latest assessment

Resource Feedback Submit
  -> LearningEventRepository.append(resource_feedback_submitted)
  -> RecomputeAssessmentService
      -> aggregate recent practice + feedback events
      -> compute rule-based scores
      -> write run.assessment_summary
      -> enqueue diagnosis refresh
      -> maybe sync learner_profile / student_profile
  -> return latest assessment

Frontend Profile Page
  -> GET run snapshot
  -> GET assessment
  -> render learner profile + assessment panel + adjustment advice
```

## 数据模型

### 1. Learning Event

新增轻量评估输入事件模型，第一版只需要支持两种事件：

- `practice_answer_submitted`
- `resource_feedback_submitted`

统一结构：

```json
{
  "event_id": "evt_xxx",
  "run_id": "run_xxx",
  "student_id": "student_xxx",
  "event_type": "practice_answer_submitted",
  "card_id": "card_xxx",
  "stage_id": "stage_xxx",
  "created_at": "2026-05-23T12:00:00Z",
  "payload": {}
}
```

#### practice_answer_submitted.payload

```json
{
  "question_id": "q_bfs_001",
  "knowledge_tags": ["graph", "bfs"],
  "is_correct": true,
  "attempt_count": 1,
  "response_text": "BFS is best for shortest path in an unweighted graph.",
  "confidence_level": "medium"
}
```

#### resource_feedback_submitted.payload

```json
{
  "resource_type": "concept_explainer",
  "helpfulness_rating": 5,
  "difficulty_rating": "appropriate",
  "want_more_like_this": true,
  "comment": "This explanation helped me separate BFS and DFS."
}
```

### 2. Assessment Summary

新增 `assessment_summary`，挂在 `run snapshot` 上，作为当前 run 的学习效果评估结果。

建议结构：

```json
{
  "knowledge_mastery": 72,
  "resource_fit_score": 81,
  "learning_risk_level": "medium",
  "weak_knowledge_tags": ["graph", "dfs"],
  "recommended_resource_types": ["practice_set", "knowledge_map"],
  "recommended_plan_adjustments": [
    "Add one reinforcement practice card for graph traversal",
    "Keep the next stage but lower difficulty slightly"
  ],
  "diagnosis_status": "pending",
  "llm_diagnosis": "The learner can distinguish the main concepts but still shows instability on DFS path-first reasoning.",
  "adjustment_rationale": "Practice performance is mixed while explanation feedback is positive, so the next step should reinforce with short targeted exercises.",
  "student_facing_summary": "You are improving, but graph traversal still needs one more round of guided practice.",
  "updated_at": "2026-05-23T12:00:00Z"
}
```

### 3. Student Profile 同步策略

第一版不新增独立的长期评估仓库，只同步稳定结论到现有 student profile。

同步不是“每次提交都写入”。只有在以下情况满足时才同步：

- `weak_topics` 发生跨阈值变化
- `resource_preference` 出现稳定偏好变化
- 当前评估相较上一次 student-level 结论有明确漂移

同步内容：

- 持续错误的知识点 -> 更新 `weak_topics`
- 长期高评分资源类型 -> 更新 `resource_preference`

这样可以避免把 student profile history 污染成逐题日志。

## 评分规则

第一版只计算 3 个核心维度。

### 1. knowledge_mastery

依据：

- 最近练习正确率
- 同一知识点连续错误情况
- 是否需要多次尝试才答对

建议规则：

- 基础分 = 最近 5 次练习正确率 `* 100`
- 同一 `knowledge_tag` 连续错 2 次，扣 15
- 若最终答对但 `attempt_count >= 3`，扣 10
- 分数下限 0，上限 100

### 2. resource_fit_score

依据：

- `helpfulness_rating`
- `difficulty_rating`
- `want_more_like_this`

建议规则：

- `helpfulness_rating` 映射基础分
- `difficulty_rating = appropriate` 加分
- `difficulty_rating = too_easy` 或 `too_hard` 扣分
- `want_more_like_this = true` 加分

### 3. learning_risk_level

依据：

- `knowledge_mastery`
- `resource_fit_score`
- 是否存在重复错误

建议规则：

- `knowledge_mastery < 50` 且存在重复错误 -> `high`
- `knowledge_mastery 50-75` 或 `resource_fit_score < 60` -> `medium`
- 其余 -> `low`

## 动态调整策略

第一版只允许输出 3 类调整建议。

### 1. 资源类型调整

- `knowledge_mastery` 低 -> 多推 `concept_explainer` / `knowledge_map`
- `knowledge_mastery` 中等但不稳定 -> 多推 `practice_set`
- `resource_fit_score` 显示代码类更受欢迎 -> 提高 `code_demo` 权重

### 2. 难度调整

- 连续错误 -> 降低难度、缩小题量
- 连续答对 -> 逐步提高练习难度

### 3. 学习计划调整

- `high` 风险 -> 插入“薄弱点巩固”建议
- `medium` 风险 -> 在当前阶段追加补强卡建议
- `low` 风险 -> 保持原路径推进

第一版只输出建议，不自动改写完整 `learning_path`。

## LLM 作用边界

### 输入

大模型只读取聚合后的结构化数据：

- 规则评分结果
- 最近练习摘要
- 最近资源反馈摘要
- 当前 learner profile

### 输出

大模型只生成：

- `llm_diagnosis`
- `adjustment_rationale`
- `student_facing_summary`

第一版要求：

- 若 LLM 失败，规则评分结果仍然有效
- `diagnosis_status` 应从 `pending` / `ready` / `failed` 中明确给出
- 前端可在 `pending` 状态先展示分数与风险

### 明确禁止

- 不允许 LLM 直接决定分数
- 不允许 LLM 直接修改核心数据库状态
- 不允许 LLM 输出未约束的自由格式对象

## API 设计

### 1. POST /api/runs/{run_id}/practice-attempts

用途：

- 提交一次练习结果
- 触发重新评估
- 返回最新 assessment

响应约束：

- 必须返回最新规则评分结果
- 不要求同步等待 LLM 诊断完成

请求体建议：

```json
{
  "card_id": "card_xxx",
  "stage_id": "stage_xxx",
  "question_id": "q_bfs_001",
  "knowledge_tags": ["graph", "bfs"],
  "is_correct": true,
  "attempt_count": 1,
  "response_text": "BFS",
  "confidence_level": "medium"
}
```

### 2. POST /api/runs/{run_id}/resource-feedback

用途：

- 提交一次资源反馈
- 触发重新评估
- 返回最新 assessment

响应约束：

- 必须返回最新规则评分结果
- 不要求同步等待 LLM 诊断完成

请求体建议：

```json
{
  "card_id": "card_xxx",
  "stage_id": "stage_xxx",
  "resource_type": "concept_explainer",
  "helpfulness_rating": 4,
  "difficulty_rating": "appropriate",
  "want_more_like_this": true,
  "comment": "Clear and useful."
}
```

### 3. GET /api/runs/{run_id}/assessment

用途：

- 单独拉取最新评估结果
- 支撑前端独立刷新评估面板

读取约束：

- 只返回已持久化的 `assessment_summary`
- 不在 GET 请求中动态重算评估

## 后端接入点

### 建议新增文件

- `backend/app/domain/models/learning_event.py`
- `backend/app/domain/models/assessment.py`
- `backend/app/persistence/learning_event_repository.py`
- `backend/app/application/record_practice_attempt_service.py`
- `backend/app/application/record_resource_feedback_service.py`
- `backend/app/application/recompute_assessment_service.py`
- `backend/app/integrations/assessment_diagnosis_client.py`

### 建议修改文件

- `backend/app/domain/models/run.py`
  - 新增 `assessment_summary`
- `backend/app/persistence/in_memory.py`
  - 让 run repository 读写 `assessment_summary`
- `backend/app/api/schemas.py`
  - 新增 assessment 相关 schema
- `backend/app/api/contracts.py`
  - 新增 assessment reader / writer contract
- `backend/app/api/runs_controller.py`
  - 新增 3 个 assessment 相关接口
- `backend/app/dependencies.py`
  - 装配 learning event repository、assessment service、assessment client
- `backend/app/orchestration/demo_orchestrator.py`
  - 保持主生成流程不变，不承接练习提交主逻辑

### 服务职责建议

#### RecordPracticeAttemptService

- 校验输入
- 写入 learning event
- 触发 `RecomputeAssessmentService`
- 返回最新 assessment

#### RecordResourceFeedbackService

- 校验输入
- 写入 learning event
- 触发 `RecomputeAssessmentService`
- 返回最新 assessment

#### RecomputeAssessmentService

- 拉取指定 run 的 practice / feedback events
- 只聚合最近窗口输入
- 计算规则评分
- 回写 `run.assessment_summary`
- 更新 learner profile
- 按阈值决定是否同步 student profile
- 异步刷新 LLM 诊断结果

第一版窗口约束建议固定为：

- 最近 5 次练习结果参与 `knowledge_mastery`
- 最近 5 次资源反馈参与 `resource_fit_score`
- 重复错误判断只看最近窗口内连续事件

## 前端展示方案

### 页面位置

第一版建议放在：

- `/runs/[runId]/profile`

原因：

1. 这里已经承接 learner profile 语义。
2. 可以形成“画像 + 评估 + 调整建议”闭环。
3. 不需要大改首页主工作台结构。

### 第一版最小交互入口

第一版必须同时补齐两个最小输入入口：

- 在 `PracticeSetCard` 中提供最小答题提交能力
- 在 profile 页或卡片区提供最小资源反馈提交能力

如果缺少这两个入口，评估闭环将只有接口和展示，没有真实数据来源。

### 新增前端类型

在 `frontend/src/lib/types.ts` 中新增：

- `AssessmentSummary`
- `PracticeAttemptPayload`
- `ResourceFeedbackPayload`

### 新增前端 API

在 `frontend/src/lib/api.ts` 中新增：

- `submitPracticeAttempt`
- `submitResourceFeedback`
- `getRunAssessment`

### 新增组件

- `frontend/src/components/profile/AssessmentPanel.tsx`
- `frontend/src/components/profile/AssessmentMetricCard.tsx`
- `frontend/src/components/profile/AssessmentAdjustmentList.tsx`
- `frontend/src/components/cards/PracticeAttemptForm.tsx`
- `frontend/src/components/profile/ResourceFeedbackForm.tsx`

### 面板结构

评估面板固定展示 4 块：

1. 掌握度
2. 资源适配度
3. 学习风险
4. 系统调整建议

可选补充：

- AI 诊断摘要
- 学生可读总结

## 数据流

```text
Frontend submit practice attempt
  -> POST /api/runs/{run_id}/practice-attempts
  -> backend stores learning event
  -> backend recomputes assessment
  -> backend updates run.assessment_summary
  -> backend optionally syncs student profile by threshold
  -> frontend refreshes assessment panel

Frontend submit resource feedback
  -> POST /api/runs/{run_id}/resource-feedback
  -> backend stores learning event
  -> backend recomputes assessment
  -> backend updates run.assessment_summary
  -> backend optionally syncs student profile by threshold
  -> frontend refreshes assessment panel

Async diagnosis refresh
  -> backend generates LLM diagnosis in background
  -> backend updates persisted assessment_summary.diagnosis_status
  -> frontend refreshes panel or accepts next read
```

## 测试策略

### 后端单测

- 练习结果写入后正确生成 `knowledge_mastery`
- 资源反馈写入后正确生成 `resource_fit_score`
- 风险等级分档符合规则
- `weak_topics` 与 `resource_preference` 可按评估结果同步更新

### 后端集成测试

- `POST practice-attempts -> GET assessment`
- `POST resource-feedback -> GET assessment`
- `GET /api/runs/{run_id}` 可带出最新 `assessment_summary`
- 规则评分成功但 LLM 诊断失败时，assessment 仍可用
- student profile 不会因每次提交都追加 history

### 前端测试

- 评估面板正常渲染
- 空状态、低分高风险状态、推荐调整状态可正常显示
- 提交练习和反馈后，面板可刷新为最新评估结果
- `diagnosis_status = pending` 时仍能正常显示规则评分
- 最小答题入口和反馈入口能真实触发接口

## 风险与控制

### 风险 1：评分不稳定或难以解释

控制：

- 使用规则分作为唯一评分来源
- 大模型只做解释，不做评分

### 风险 2：第一版改动面过大

控制：

- 不引入行为埋点
- 不自动重排完整 learning path
- 先挂载评估结果到 run 与 profile 页面
- 不把 LLM 诊断放进热路径

### 风险 3：run 与 student profile 状态不一致

控制：

- 定义 run 为当前评估结果真相源
- student profile 只同步稳定结论，不回写历史 run
- student profile 只在跨阈值变化时写历史

### 风险 4：事件数量增长导致重算越来越慢

控制：

- 规则评估只看最近固定窗口
- GET assessment 不做即时重算

## 第一版验收标准

完成后，系统应满足：

1. 学生提交练习结果后，系统可生成结构化学习效果评估。
2. 学生提交资源反馈后，系统可更新资源适配判断。
3. 系统在 LLM 未返回时仍可展示规则评分结果。
4. 系统可输出 AI 诊断和调整建议。
5. 评估结果可影响 `learner_profile` 中的薄弱点和资源偏好。
6. 前端可完整展示“画像 + 评估 + 调整建议”闭环。
7. 前端存在真实可用的最小答题入口和反馈入口。

## 推荐实施顺序

1. 定义 `learning_event` 与 `assessment_summary` 数据结构
2. 完成内存仓库与 API schema
3. 完成 practice attempt / resource feedback 写入接口
4. 完成规则评估服务
5. 接入 LLM 诊断客户端
6. 回写 run 与 student profile
7. 完成前端 assessment panel
8. 补齐单测与集成测试

## 后续扩展方向

第一版稳定后，可以继续扩展：

- 点击 / 停留时长 / 完成率行为埋点
- 自动插入补强 stage
- 更细粒度知识点掌握追踪
- 跨 run 趋势分析
- 学生群体画像与班级看板
