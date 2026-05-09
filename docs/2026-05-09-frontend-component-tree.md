# 数据结构学习包前端组件树

日期：2026-05-09
状态：READY
用途：

- 把页面骨架转成可实现的组件结构
- 给前端实现提供稳定分层
- 给状态流、卡片渲染、局部补全提供落点

依赖：

- `C:\Users\26719\Desktop\work\docs\2026-05-09-plan-design-review-summary.md`
- `C:\Users\26719\Desktop\work\docs\2026-05-09-resource-card-design-summary.md`
- `C:\Users\26719\Desktop\work\docs\2026-05-09-resource-card-schema.md`

## 1. 顶层目标

这一版前端不是“聊天页 + 一串结果消息”，而是：

- 左侧聊天副驾驶
- 右侧学习工作台

所以组件树必须反映这种主次关系：

- 左侧组件负责输入、补问、阶段摘要、继续交互
- 右侧组件负责学习包总览、路径结构、阶段内容、卡片渲染

## 2. 顶层页面组件

建议顶层页面命名：

- `LearningPackagePage`

职责：

- 拉取当前 `run`
- 订阅 `SSE`
- 持有页面级状态
- 把左栏和右栏拼起来

建议结构：

```text
LearningPackagePage
├─ PageShell
│  ├─ CopilotSidebar
│  └─ LearningWorkspace
└─ OverlayLayer
```

## 3. 页面级状态

`LearningPackagePage` 建议持有这些状态：

- `activeRun`
- `runStatus`
- `runEvents`
- `learnerProfile`
- `retrievalSnapshotSummary`
- `learningPath`
- `cardsByStage`
- `selectedStageId`
- `sidebarCollapsed`
- `sseConnectionState`
- `pendingActions`

不要把这些状态过早分散到每一张卡内部。

## 4. PageShell

建议组件：

- `PageShell`

职责：

- 负责左右布局
- 响应式切换桌面/移动结构
- 控制左栏收窄与右栏主舞台比例

建议 props：

- `sidebarCollapsed`
- `onToggleSidebar`
- `workspaceReady`

## 5. 左侧聊天副驾驶组件树

```text
CopilotSidebar
├─ SidebarHeader
├─ ConversationSummary
├─ PromptComposer
├─ FollowupQuestionList
├─ StageEventFeed
└─ SidebarActions
```

### 5.1 `CopilotSidebar`

职责：

- 承载左侧所有副驾驶功能
- 在生成完成后切到收窄模式

建议 props：

- `collapsed`
- `runStatus`
- `conversationSummary`
- `followupQuestions`
- `recentEvents`

### 5.2 `SidebarHeader`

职责：

- 显示当前任务标题
- 显示当前模式，如“正在生成”“已生成学习包”

### 5.3 `ConversationSummary`

职责：

- 用很短的结构化摘要显示：
  - 学生输入了什么
  - 系统识别出的薄弱点
  - 目标类型和时间预算

不要把完整聊天记录永远摊开。

### 5.4 `PromptComposer`

职责：

- 接收继续追问
- 接收微调请求
- 发起新一轮补充生成

建议子组件：

```text
PromptComposer
├─ ComposerInput
├─ ComposerHint
└─ ComposerSubmitButton
```

### 5.5 `FollowupQuestionList`

职责：

- 承载系统补问
- 承载尚未回答的 уточ问

### 5.6 `StageEventFeed`

职责：

- 显示安静型关键事件
- 只显示关键节点，不显示过细日志

建议显示：

- 已理解薄弱点
- 已锁定主题
- 已完成检索
- 已生成学习骨架
- 已补全某张卡

### 5.7 `SidebarActions`

职责：

- 放置页面级轻动作

建议动作：

- `继续补充说明`
- `重新生成整份学习包`
- `展开详细过程`

## 6. 右侧学习工作台组件树

```text
LearningWorkspace
├─ WorkspaceHeader
├─ LearningPackageOverview
├─ StageNavigation
├─ StageList
│  └─ StageSection*
│     ├─ StageHeader
│     ├─ PathProgressInline
│     ├─ PrimaryCardSlot
│     ├─ SecondaryCardSlot
│     ├─ ActionCardSlot
│     ├─ ImplementationCardSlot
│     └─ StageFooter
└─ WorkspaceFooter
```

## 7. `LearningWorkspace`

职责：

- 承载学习包主舞台
- 维持“先总览，再阶段推进”的主阅读顺序

建议 props：

- `learningPath`
- `cardsByStage`
- `selectedStageId`
- `runStatus`

## 8. `WorkspaceHeader`

职责：

- 显示学习包标题
- 显示整体状态
- 显示轻量可信提示

建议内容：

- “专属学习包已生成”
- “基于 12 个知识单元组织”
- “当前聚焦：树 / 图 / 排序”

## 9. `LearningPackageOverview`

职责：

- 承接右侧第一屏
- 先解释这份学习包是什么
- 再高亮第一步

建议子组件：

```text
LearningPackageOverview
├─ OverviewHeader
├─ WeakPointSummary
├─ GoalSummary
├─ StageOverviewList
├─ FirstActionHighlight
└─ OverviewCitationSummary
```

### 9.1 `WeakPointSummary`

展示：

- 当前薄弱点判断
- 为什么系统这样判断

### 9.2 `GoalSummary`

展示：

- 目标类型
- 时间预算
- 推荐学习节奏

### 9.3 `StageOverviewList`

展示：

- 各学习阶段名称
- 各阶段目标

### 9.4 `FirstActionHighlight`

展示：

- 现在先做什么
- 例如“先读遍历差异讲解，再看关系图”

## 10. `StageNavigation`

职责：

- 提供按学习阶段组织的轻导航
- 支持滚动定位或阶段切换

建议子组件：

```text
StageNavigation
└─ StageNavItem*
```

每个 `StageNavItem` 建议显示：

- 阶段名称
- 当前/已完成/待开始状态

不要在导航里放资源类型标签。

## 11. `StageList` 与 `StageSection`

### 11.1 `StageList`

职责：

- 负责按顺序渲染多个阶段

### 11.2 `StageSection`

职责：

- 表达一个学习阶段的完整内容区

建议 props：

- `stage`
- `cards`
- `isCurrent`
- `isExpanded`

建议结构：

```text
StageSection
├─ StageHeader
├─ PathProgressInline
├─ PrimaryCardSlot
├─ SecondaryCardSlot
├─ ActionCardSlot
├─ ImplementationCardSlot
└─ StageFooter
```

## 12. 阶段级组件说明

### 12.1 `StageHeader`

展示：

- 阶段标题
- 阶段目标
- 当前阶段状态

### 12.2 `PathProgressInline`

职责：

- 让学习路径在阶段内持续可见
- 但不能重复成大块总览卡

展示：

- 当前阶段在整条路径中的位置
- 上一阶段/下一阶段提示

### 12.3 `PrimaryCardSlot`

职责：

- 固定放讲解卡
- 默认展开

### 12.4 `SecondaryCardSlot`

职责：

- 固定放知识图卡
- 默认摘要态

### 12.5 `ActionCardSlot`

职责：

- 固定放练习题卡
- 默认展开

### 12.6 `ImplementationCardSlot`

职责：

- 固定放代码演示卡
- 默认摘要态

### 12.7 `StageFooter`

职责：

- 显示阶段级补充动作
- 显示轻量依据入口

建议动作：

- `继续下一阶段`
- `补全这一阶段缺失内容`

## 13. 通用卡片组件树

所有卡片应共享统一外壳组件：

```text
ResourceCardFrame
├─ CardHeader
├─ CardStatusBadge
├─ CardSummaryTags
├─ CardBody
├─ CitationSummaryBar
├─ ExpandCollapseControl
├─ ErrorState
└─ CardActions
```

## 14. 通用卡片组件说明

### 14.1 `ResourceCardFrame`

职责：

- 处理统一外观
- 处理展开/收起
- 处理状态外壳

### 14.2 `CardHeader`

展示：

- `title`
- `subtitle`

### 14.3 `CardStatusBadge`

展示：

- `pending`
- `streaming`
- `ready`
- `partial`
- `failed`

注意：

- 视觉上要安静，不做过强警报感

### 14.4 `CardSummaryTags`

展示：

- 知识点标签
- 阶段标签
- 主题标签

### 14.5 `CitationSummaryBar`

职责：

- 默认显示简短依据摘要

建议展示：

- “基于：前序遍历 / BFS vs DFS / 快排 partition”

### 14.6 `ErrorState`

职责：

- 在卡内表达失败
- 不升级成全局故障

建议内容：

- 简短说明
- 为什么缺失
- 可恢复动作

### 14.7 `CardActions`

建议支持：

- `补全这部分学习包`
- `重新生成这张卡`
- `查看依据详情`

## 15. 5 类卡片具体组件

```text
ConceptExplainerCard
KnowledgeMapCard
PracticeSetCard
CodeDemoCard
LearningPathCard
```

它们都包在 `ResourceCardFrame` 里。

### 15.1 `ConceptExplainerCard`

建议结构：

```text
ConceptExplainerCard
├─ DiagnosisBlock
├─ CoreExplanationBlock
├─ KeyPointsList
├─ CommonTrapsList
├─ MiniExample
└─ NextBridgeHint
```

### 15.2 `KnowledgeMapCard`

建议结构：

```text
KnowledgeMapCard
├─ MapTitle
├─ MapCanvas
├─ FocusNodeLegend
└─ ReadingHint
```

### 15.3 `PracticeSetCard`

建议结构：

```text
PracticeSetCard
├─ PracticeGoal
├─ QuestionList
│  └─ QuestionItem*
├─ SuccessCriteria
└─ NextBridgeHint
```

### 15.4 `CodeDemoCard`

建议结构：

```text
CodeDemoCard
├─ ScenarioLabel
├─ CodeSnippetBlock
├─ LineNotes
├─ ImplementationFocusList
├─ CommonBugHint
└─ NextBridgeHint
```

### 15.5 `LearningPathCard`

建议结构：

```text
LearningPathCard
├─ PathTitle
├─ EstimatedTime
├─ StageStepper
├─ FirstActionHighlight
└─ WhyThisOrderNote
```

## 16. SSE 与组件更新关系

前端接收 `SSE` 后，建议这样更新：

### 16.1 页面级更新

- `LearningPackagePage`
  - 更新 `runStatus`
  - 更新 `selectedStageId`

### 16.2 左侧栏更新

- `StageEventFeed`
  - 仅追加关键事件

### 16.3 右侧工作台更新

- `LearningPackageOverview`
  - 更新总览状态
- `StageSection`
  - 更新对应阶段卡片状态
- `ResourceCardFrame`
  - 更新卡片 `status` / `error` / `body`

不要让每个组件都自己订阅 `SSE`。

## 17. 移动端折叠建议

虽然当前主设计是桌面端，但组件树应支持移动端降级。

建议：

- `PageShell`
  - 由左右双栏切到上下单栏
- `CopilotSidebar`
  - 折成顶部摘要 + 底部抽屉
- `LearningWorkspace`
  - 仍保留“总览 -> 阶段 -> 卡片”的顺序

## 18. 第一版不建议拆出的组件

第一版先不要过度拆出：

- 独立的全局日志面板
- 独立的复杂引用分析面板
- 多层拖拽式卡片容器
- 多列对比式卡片布局系统

先把主路径组件做稳。

## 19. 推荐实现顺序

### 第 1 步

先实现：

- `LearningPackagePage`
- `PageShell`
- `CopilotSidebar`
- `LearningWorkspace`

### 第 2 步

再实现：

- `LearningPackageOverview`
- `StageNavigation`
- `StageSection`

### 第 3 步

再实现统一卡片框架：

- `ResourceCardFrame`
- `CardHeader`
- `CardStatusBadge`
- `CitationSummaryBar`
- `CardActions`

### 第 4 步

最后实现 5 类卡片具体组件。

## 20. 下一步建议

这份组件树定完后，最自然的下一步有两个：

1. 反推前端路由与状态管理结构
2. 反推后端 API 与 SSE 事件协议

如果只能先做一个，建议先做：

- 后端 API 与 SSE 事件协议

因为页面组件树现在已经比较稳定了，下一步最值得打通的是“数据怎么喂进来”。

