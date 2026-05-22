# 演示型画像驾驶舱设计

日期：2026-05-22
状态：待评审

## 目标

把当前 `/runs/[runId]/profile` 从“信息卡列表页”升级成“比赛演示型画像驾驶舱”，让评委在前几秒就看懂：

1. 系统已经理解了这个学生
2. 画像是六维的、结构化的
3. 画像会随着 followup 动态生长
4. 画像不仅展示，还驱动后续学习资源

## 设计结论

采用 `方案 B：演示型画像驾驶舱`。

不做纯静态海报式大屏，也不做过度赛博的数据面板，而是走“强首屏冲击 + 快速读懂 + 可答辩讲述”的产品表达。

## 范围

本轮只增强画像详情页：

- `frontend/src/app/runs/[runId]/profile/page.tsx`

不扩展到整个学习工作台主界面的大重构。

主页和 sidebar 保持现有入口与摘要能力，仅作为导流，不承担本轮展示主舞台。

## 页面结构

页面按 4 个区域组织：

### 1. 英雄首屏

目的：
让评委 3 秒内知道这个学生当前是什么类型、系统给出的主要判断是什么。

内容：

- 大标题 `Learner Profile`
- 一句结论型摘要
- 当前目标 / 时间预算 / 更新时间
- 标签组，例如：
  - `Graph weak`
  - `Code-first`
  - `3-day window`
- 六维总览主视觉

### 2. 六维画像矩阵

目的：
把“六维画像”从字段列表升级成“系统判断结果矩阵”。

展示维度：

- 专业背景
- 学习目标
- 知识基础
- 薄弱点
- 认知风格
- 资源偏好

每张卡片展示：

- 维度标题
- 当前判断值
- 一句解释
- 可选 evidence
- 最近更新态（若有）

### 3. 画像结论区

目的：
帮助答辩时直接讲“画像如何驱动资源生成”。

固定为 3 个结论块：

- `Primary Risk`
- `Best Resource Match`
- `Current Study Strategy`

每块是一句高密度结论，而不是字段堆叠。

### 4. 画像成长轨迹

目的：
强调“随学随新”。

展示：

- 更新时间线
- 来源，例如 `followup`
- 变化字段
- 前后变化值

最近一次更新应被明显突出。

## 视觉语言

整体风格：温暖、现代、带数据感，但避免“赛博炫技”。

### 基础气质

- 背景：浅暖底色 + 轻微渐变 + 少量数据装饰
- 标题：高对比、大字号、结论感
- 卡片：大圆角、大留白、轻边框、柔阴影
- 强调色：一组用于分析，一组用于最近变化

### 首屏重点

首屏不是普通标题栏，而是一个视觉舞台：

- 左侧是结论与元信息
- 右侧是六维总览主视觉
- 底部是标签组

### 卡片表达

六维卡片必须像“判断卡”，不是 CRUD 字段卡：

- value 更大
- 标题更克制
- summary 为一句完整解释
- 最近更新的卡带明显强调态

### 轨迹表达

更新历史使用时间线/变化卡，而不是普通日志列表。

## 组件方案

目标组件树：

```text
RunProfileRoute
  -> LearnerProfilePage
    -> ProfileHero
      -> ProfileOverviewGraphic
    -> ProfileDimensionGrid
      -> LearnerProfileDimensionCard * 6
    -> ProfileInsights
    -> ProfileHistoryList
```

### 页面层

- `frontend/src/app/runs/[runId]/profile/page.tsx`

职责：

- 拉取 `run snapshot`
- 拉取 `student profile`
- 提炼展示所需 view model
- 不直接承担展示结构

### 主装配页

- `frontend/src/components/profile/LearnerProfilePage.tsx`

职责：

- 负责四大区域排版
- 接收数据，不直接做复杂推导

### 新增组件

- `ProfileHero.tsx`
- `ProfileOverviewGraphic.tsx`
- `ProfileDimensionGrid.tsx`
- `ProfileInsights.tsx`

### 已有组件升级

- `LearnerProfileDimensionCard.tsx`
- `ProfileHistoryList.tsx`

### 建议新增 view-model 文件

- `frontend/src/components/profile/profile-view-model.ts`

职责：

- 从原始 `LearnerProfile` 提炼展示文案
- 生成首屏标签
- 生成 3 个结论块
- 生成六维主视觉所需结构

## 数据策略

本轮不改后端协议。

前端优先复用现有：

- `learnerProfile`
- `profile_history`
- `runId`
- `studentId`

新增的“展示语言”全部在前端 view model 层完成，不把比赛演示文案逻辑压回后端。

## 交互策略

### 加载体验

- 首屏骨架屏
- 分区轻微 stagger reveal

### 最近更新反馈

- 最近变动的维度卡高亮
- 轨迹区默认展示最新一次变化

### 可读性优先

- 不引入复杂持续动效
- 不引入重图表依赖
- 优先稳定、可控、好投屏

## 约束

### 本轮不做

- 重构整个学习工作台视觉体系
- 引入外部重量级图表库
- 改写后端画像协议
- 做账号系统级多用户画像面板

### 必须保证

- 现有 `/runs/[runId]/profile` 数据流不被打断
- 移动端仍可读
- 大屏投屏时信息清晰
- 不影响当前已有测试与构建链路

## 推荐实现顺序

1. 重构 `LearnerProfilePage` 布局骨架
2. 实现 `ProfileHero`
3. 实现 `ProfileOverviewGraphic`
4. 升级 `LearnerProfileDimensionCard`
5. 实现 `ProfileInsights`
6. 升级 `ProfileHistoryList`
7. 统一动画、配色和节奏

## 验收标准

完成后，画像页应满足：

1. 第一屏即可读出学生当前的主要学习画像结论
2. 六维画像不再是字段列表，而是判断矩阵
3. 页面能明确展示“画像如何变化”
4. 页面气质明显偏比赛演示，而不是后台管理页
5. 现有数据流、构建、测试保持可运行
