# 数据结构学习包后端 API 与 SSE 协议

日期：2026-05-09
状态：READY
用途：

- 给主后端实现提供接口契约
- 给前端组件树提供稳定数据入口
- 给异步任务流、统一 `run` 状态中心和 `SSE` 推送对齐语言

依赖：

- `C:\Users\26719\Desktop\work\docs\2026-05-08-data-structures-rag-engineering-checklist.md`
- `C:\Users\26719\Desktop\work\docs\2026-05-09-resource-card-schema.md`
- `C:\Users\26719\Desktop\work\docs\2026-05-09-frontend-component-tree.md`

## 1. 目标

这一版 API 和 `SSE` 契约要保证四件事：

1. 前端能创建一个新的学习包生成任务
2. 前端能拉取当前 `run` 的完整快照
3. 前端能持续接收关键状态和卡片更新
4. 前端能对单张卡发起“补全这部分学习包”的动作

## 2. 顶层资源模型

第一版围绕这 4 类顶层资源展开：

- `run`
- `run_event`
- `retrieval_snapshot`
- `resource_card`

前端主舞台默认围绕：

- `run`

来工作。

## 3. API 列表

建议第一版只做这些接口：

1. `POST /api/runs`
2. `GET /api/runs/{run_id}`
3. `GET /api/runs/{run_id}/events`
4. `GET /api/runs/{run_id}/stream`
5. `POST /api/runs/{run_id}/cards/{card_id}/regenerate`
6. `POST /api/runs/{run_id}/cancel`
7. `POST /api/runs/{run_id}/followups`

不要一开始就做太多“未来也许会用”的接口。

## 4. 创建 run

### 4.1 接口

`POST /api/runs`

### 4.2 请求头

```http
Idempotency-Key: lp_20260509_001
Content-Type: application/json
```

### 4.3 请求体

```json
{
  "user_input": "我数据结构里树和图很弱，准备期末，想补基础再刷题。",
  "goal_type": "final-exam",
  "time_budget": "7_days",
  "preferred_resource_style": ["explanation", "quiz", "code-demo"],
  "course_scope": ["tree", "graph", "sorting"]
}
```

### 4.4 语义

- 如果幂等键对应的 `run` 已存在，直接返回已有 `run`
- 如果不存在，创建新 `run`

### 4.5 响应

```json
{
  "run_id": "run_20260509_001",
  "status": "pending",
  "current_stage": "run_created",
  "stream_url": "/api/runs/run_20260509_001/stream",
  "poll_url": "/api/runs/run_20260509_001",
  "created_at": "2026-05-09T10:15:12+08:00"
}
```

## 5. 获取 run 全量快照

### 5.1 接口

`GET /api/runs/{run_id}`

### 5.2 用途

给前端在以下场景使用：

- 首次进入页面
- SSE 断线后重建本地状态
- 页面刷新后恢复

### 5.3 响应结构

```json
{
  "run_id": "run_20260509_001",
  "status": "streaming",
  "current_stage": "stage_1_foundation",
  "learner_profile": {
    "weak_topics": ["tree", "graph"],
    "goal_type": "final-exam",
    "goal_depth": "foundation_to_practice",
    "time_budget": "7_days",
    "preferred_resource_style": ["explanation", "quiz", "code-demo"],
    "prior_knowledge": "partial",
    "common_mistake_signals": ["bfs_dfs_confusion", "tree_traversal_confusion"]
  },
  "retrieval_snapshot_summary": {
    "snapshot_id": "snapshot_20260509_001",
    "knowledge_version": "2026-05-09.1",
    "unit_count": 12
  },
  "learning_path": {
    "path_title": "先分清遍历与搜索，再用练习和代码钉住实现",
    "estimated_total_time": "18 分钟",
    "current_stage_index": 1,
    "stages": [
      {
        "stage_id": "stage_1_foundation",
        "label": "理解核心差异",
        "status": "current",
        "goal": "先分清遍历与搜索的本质区别"
      },
      {
        "stage_id": "stage_2_practice",
        "label": "做题验证",
        "status": "upcoming",
        "goal": "通过小题确认你真的不再混淆"
      }
    ]
  },
  "cards_by_stage": {
    "stage_1_foundation": [
      {
        "card_id": "card_001",
        "card_type": "concept_explainer",
        "status": "ready"
      }
    ]
  },
  "sidebar_summary": {
    "input_summary": "树和图薄弱，目标是期末补基础",
    "latest_key_events": [
      "已识别薄弱点",
      "已冻结知识快照",
      "已生成第一阶段学习骨架"
    ]
  },
  "timeouts": {
    "run_deadline_at": "2026-05-09T10:17:12+08:00"
  },
  "cancel_state": "active",
  "created_at": "2026-05-09T10:15:12+08:00",
  "updated_at": "2026-05-09T10:15:55+08:00"
}
```

## 6. 获取 run 事件列表

### 6.1 接口

`GET /api/runs/{run_id}/events`

### 6.2 用途

给：

- 左侧关键事件回看
- 调试工具
- 测试回放

### 6.3 查询参数

- `limit`
- `after_event_id`

### 6.4 响应

```json
{
  "run_id": "run_20260509_001",
  "events": [
    {
      "event_id": "evt_001",
      "event_type": "run_created",
      "stage": "system",
      "payload": {
        "message": "已创建学习包任务"
      },
      "created_at": "2026-05-09T10:15:12+08:00"
    }
  ]
}
```

## 7. SSE 主通道

### 7.1 接口

`GET /api/runs/{run_id}/stream`

### 7.2 用途

这是前端主页面的实时状态通道。

要求：

- 前端只订阅这一个主 `SSE`
- 不要让单张卡各自订阅

### 7.3 Header

```http
Accept: text/event-stream
Cache-Control: no-cache
```

### 7.4 事件设计原则

`SSE` 事件应满足：

- 事件名稳定
- 只推关键状态，不推噪音日志
- 事件数据能直接映射到前端组件

### 7.5 建议事件类型

第一版建议推这些事件：

- `run_status`
- `profile_ready`
- `snapshot_frozen`
- `path_ready`
- `card_ready`
- `card_updated`
- `card_failed`
- `card_regenerating`
- `card_regenerated`
- `run_completed`
- `run_failed`
- `run_cancelled`
- `heartbeat`

## 8. SSE 事件载荷

### 8.1 `run_status`

```text
event: run_status
data: {
  "run_id": "run_20260509_001",
  "status": "streaming",
  "current_stage": "stage_1_foundation",
  "message": "正在整理第一阶段学习内容"
}
```

### 8.2 `profile_ready`

```text
event: profile_ready
data: {
  "run_id": "run_20260509_001",
  "learner_profile": {
    "weak_topics": ["tree", "graph"],
    "goal_type": "final-exam",
    "common_mistake_signals": ["bfs_dfs_confusion"]
  },
  "sidebar_message": "已识别你的当前薄弱点"
}
```

### 8.3 `snapshot_frozen`

```text
event: snapshot_frozen
data: {
  "run_id": "run_20260509_001",
  "snapshot_id": "snapshot_20260509_001",
  "knowledge_version": "2026-05-09.1",
  "unit_count": 12,
  "sidebar_message": "已锁定本次学习包的知识依据"
}
```

### 8.4 `path_ready`

```text
event: path_ready
data: {
  "run_id": "run_20260509_001",
  "learning_path": {
    "path_title": "先分清遍历与搜索，再做题，再看代码",
    "current_stage_index": 1,
    "stages": [
      {
        "stage_id": "stage_1_foundation",
        "label": "理解核心差异",
        "status": "current"
      }
    ]
  },
  "workspace_message": "学习路径已生成"
}
```

### 8.5 `card_ready`

```text
event: card_ready
data: {
  "run_id": "run_20260509_001",
  "stage_id": "stage_1_foundation",
  "card": {
    "card_id": "card_001",
    "card_type": "concept_explainer",
    "title": "先搞清楚树的遍历为什么会混",
    "status": "ready",
    "priority": "primary",
    "default_expanded": true,
    "summary_tags": ["树", "前序遍历", "递归"],
    "citations": [
      {
        "unit_id": "tree-preorder-traversal-concept-v1",
        "version": "2026-05-09.1",
        "label": "前序遍历",
        "reason": "用于解释根左右顺序与递归访问位置"
      }
    ],
    "source_snapshot_ids": ["snapshot_20260509_001"],
    "retryable": true,
    "error": null,
    "actions": [
      {
        "action_id": "regenerate-card",
        "label": "补全这部分学习包",
        "kind": "regenerate_card"
      }
    ],
    "body": {
      "body_type": "concept_explainer_body",
      "diagnosis": {
        "weak_point_summary": "你当前最容易把前序遍历和层序遍历混在一起。",
        "why_this_happens": "你记住了部分顺序词，但还没有把访问时机和递归结构连起来。"
      },
      "core_explanation": {
        "headline": "先抓住“什么时候访问当前节点”",
        "paragraphs": [
          "前序遍历是先处理当前节点，再进入左右子树。"
        ]
      },
      "key_points": [
        "visit 发生在递归之前"
      ],
      "common_traps": [
        "把根左右误当成按层访问"
      ],
      "mini_example": {
        "prompt": "A(B, C) 的前序遍历是什么？",
        "answer": "A B C"
      },
      "next_bridge": "接下来先看知识图，再做一题。"
    }
  }
}
```

### 8.6 `card_failed`

```text
event: card_failed
data: {
  "run_id": "run_20260509_001",
  "stage_id": "stage_1_foundation",
  "card_id": "card_004",
  "card_type": "code_demo",
  "status": "failed",
  "error": {
    "code": "generation_timeout",
    "message": "这部分代码演示暂时没准备好",
    "recover_hint": "可以补全这张卡"
  }
}
```

### 8.7 `card_regenerating`

```text
event: card_regenerating
data: {
  "run_id": "run_20260509_001",
  "card_id": "card_004",
  "stage_id": "stage_1_foundation",
  "status": "streaming",
  "message": "正在补全这部分学习包"
}
```

### 8.8 `card_regenerated`

```text
event: card_regenerated
data: {
  "run_id": "run_20260509_001",
  "card_id": "card_004",
  "stage_id": "stage_1_foundation",
  "status": "ready",
  "message": "这张卡已补全"
}
```

### 8.9 `run_completed`

```text
event: run_completed
data: {
  "run_id": "run_20260509_001",
  "status": "completed",
  "message": "整份学习包已准备好"
}
```

### 8.10 `heartbeat`

```text
event: heartbeat
data: {
  "run_id": "run_20260509_001",
  "ts": "2026-05-09T10:15:44+08:00"
}
```

## 9. 单卡补全接口

### 9.1 接口

`POST /api/runs/{run_id}/cards/{card_id}/regenerate`

### 9.2 用途

给失败卡或部分完成卡使用。

### 9.3 请求体

```json
{
  "reason": "user_requested",
  "hint": "继续补全这部分学习包"
}
```

### 9.4 响应

```json
{
  "run_id": "run_20260509_001",
  "card_id": "card_004",
  "accepted": true,
  "status": "queued"
}
```

## 10. 取消 run 接口

### 10.1 接口

`POST /api/runs/{run_id}/cancel`

### 10.2 请求体

```json
{
  "reason": "user_cancelled"
}
```

### 10.3 响应

```json
{
  "run_id": "run_20260509_001",
  "status": "cancelling"
}
```

## 11. 继续追问接口

### 11.1 接口

`POST /api/runs/{run_id}/followups`

### 11.2 用途

给左侧副驾驶输入框用。

### 11.3 请求体

```json
{
  "message": "我其实更怕排序题，能把快排和归并再讲细一点吗？"
}
```

### 11.4 响应

```json
{
  "run_id": "run_20260509_001",
  "accepted": true,
  "status": "followup_received"
}
```

说明：

- 第一版可以选择把 followup 处理成新一轮局部生成
- 或创建新的子任务事件

但前端语义上要让它看起来像：

- 继续补充当前学习包

## 12. 错误语义

第一版建议统一错误语义，不要把内部异常直接暴露给前端。

建议错误码：

- `generation_timeout`
- `retrieval_unavailable`
- `snapshot_missing`
- `card_not_retryable`
- `run_cancelled`
- `rate_limited`

前端主界面应该消费：

- 用户可理解的信息
- 是否可补全
- 是否需要等待

## 13. 前端使用策略

前端建议按下面的顺序工作：

1. `POST /api/runs`
2. 拿到 `run_id`
3. 立即订阅 `GET /api/runs/{run_id}/stream`
4. 同时拉一次 `GET /api/runs/{run_id}` 做初始化
5. 之后主页面完全围绕 `SSE` 更新
6. `SSE` 断线时重新拉 `GET /api/runs/{run_id}`

## 14. 第一版不建议做的协议复杂度

- 不要先做多个 `SSE` 通道
- 不要先做 WebSocket 双向协议
- 不要先做卡片级独立 stream
- 不要先做复杂分页式事件回放
- 不要先做多层补全动作类型

## 15. 下一步建议

这份 API 与 `SSE` 契约定完后，最自然的下一步有两个：

1. 反推主后端模块结构
2. 反推检索服务接口

如果只能先做一个，建议先做：

- 主后端模块结构

因为页面、状态、协议现在都已经比较稳定，接下来最值钱的是把服务内部怎么分层钉住。

