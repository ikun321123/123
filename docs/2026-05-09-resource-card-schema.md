# 数据结构学习包资源卡片字段结构定义

日期：2026-05-09
状态：READY
用途：

- 统一前端组件输入
- 统一后端资源生成输出
- 统一测试 fixture 结构
- 对齐 `RunState` / `RunEvent` / `RetrievalSnapshot`

依赖：

- `C:\Users\26719\Desktop\work\docs\2026-05-08-data-structures-rag-engineering-checklist.md`
- `C:\Users\26719\Desktop\work\docs\2026-05-09-resource-card-design-summary.md`
- `C:\Users\26719\Desktop\work\docs\2026-05-09-atomic-teaching-unit-schema.md`

## 1. 设计目标

这份文档要解决的是：

- 5 类卡片共享哪些字段
- 各类卡片自己的 `body` 长什么样
- 哪些字段负责状态
- 哪些字段负责引用依据
- 哪些字段支持局部补全

原则很简单：

- 卡片必须共用统一外壳
- 卡片内容体必须类型化
- 卡片必须天然支持引用依据、失败、补全和阶段归属

## 2. 统一外壳

所有卡片都遵循统一 `ResourceCard` 外壳。

```json
{
  "card_id": "card-tree-stage-1-explainer-001",
  "run_id": "run_20260509_001",
  "stage_id": "stage_1_foundation",
  "card_type": "concept_explainer",
  "title": "先搞清楚树的遍历为什么会混",
  "subtitle": "这一阶段先建立遍历顺序和递归结构的认知",
  "status": "ready",
  "priority": "primary",
  "default_expanded": true,
  "retryable": true,
  "error": null,
  "summary_tags": ["树", "前序遍历", "递归"],
  "citations": [
    {
      "unit_id": "tree-preorder-traversal-concept-v1",
      "version": "2026-05-09.1",
      "label": "前序遍历",
      "reason": "用于解释根左右顺序与递归访问位置"
    }
  ],
  "source_snapshot_ids": ["snapshot_20260509_tree_01"],
  "actions": [
    {
      "action_id": "regenerate-card",
      "label": "补全这部分学习包",
      "kind": "regenerate_card"
    }
  ],
  "body": {}
}
```

## 3. 外壳字段定义

### 3.1 标识字段

- `card_id`
  - 卡片唯一标识

- `run_id`
  - 所属生成任务

- `stage_id`
  - 所属学习阶段
  - 例如：
    - `stage_1_foundation`
    - `stage_2_structure`
    - `stage_3_practice`
    - `stage_4_implementation`

### 3.2 类型字段

- `card_type`
  - 固定枚举：
    - `concept_explainer`
    - `knowledge_map`
    - `practice_set`
    - `code_demo`
    - `learning_path`

### 3.3 展示字段

- `title`
- `subtitle`
- `summary_tags`

要求：

- `title` 负责告诉用户这张卡是什么
- `subtitle` 负责告诉用户它在当前阶段的作用
- `summary_tags` 负责轻量传达主题与依据

### 3.4 状态字段

- `status`
  - 固定枚举：
    - `pending`
    - `streaming`
    - `ready`
    - `partial`
    - `failed`

- `priority`
  - 固定枚举：
    - `primary`
    - `secondary`
    - `action`
    - `implementation`
    - `structural`

建议映射：

- 讲解卡：`primary`
- 知识图：`secondary`
- 练习题：`action`
- 代码演示：`implementation`
- 学习路径：`structural`

- `default_expanded`
  - 是否默认展开

- `retryable`
  - 是否允许局部补全

- `error`
  - 如果失败，放结构化错误对象

```json
{
  "code": "generation_timeout",
  "message": "这部分代码演示暂时没准备好",
  "recover_hint": "可以补全这张卡"
}
```

### 3.5 引用字段

- `citations`
  - 默认对前端可见的是摘要层
  - 展开后再展示详细理由

- `source_snapshot_ids`
  - 对应冻结检索快照

### 3.6 行为字段

- `actions`
  - 支持卡片级动作

第一版建议只支持：

- `regenerate_card`

不建议第一版加入太多动作类型。

## 4. 5 类卡片的内容体定义

## 4.1 讲解卡 `concept_explainer`

角色：

- 阶段主卡

建议 `body`：

```json
{
  "body_type": "concept_explainer_body",
  "diagnosis": {
    "weak_point_summary": "你现在最容易把前序遍历和层序遍历混在一起。",
    "why_this_happens": "你已经记住了部分顺序词，但还没有把访问顺序和递归结构连起来。"
  },
  "core_explanation": {
    "headline": "先抓住“访问当前节点发生在什么时候”",
    "paragraphs": [
      "前序遍历不是单纯背根左右，而是当前节点先处理，再进入左右子树。",
      "层序遍历则不是递归优先，而是按层逐步扩展。"
    ]
  },
  "key_points": [
    "前序遍历的 visit 发生在递归之前",
    "层序遍历通常借助队列而不是递归"
  ],
  "common_traps": [
    "把“根左右”误写成“按层访问”",
    "代码里 visit 的位置放错"
  ],
  "mini_example": {
    "prompt": "给定 A(B, C)，前序遍历是什么？",
    "answer": "A B C"
  },
  "next_bridge": "看完后先用右侧知识图把遍历关系钉住，再做一题。"
}
```

要求：

- 文字不宜过长
- 必须包含“你当前薄弱点”和“为什么会错”
- 必须给出下一步引导

## 4.2 知识图卡 `knowledge_map`

角色：

- 强辅助卡

建议 `body`：

```json
{
  "body_type": "knowledge_map_body",
  "map_title": "树遍历关系图",
  "map_mode": "concept_graph",
  "nodes": [
    { "id": "preorder", "label": "前序遍历", "kind": "concept" },
    { "id": "inorder", "label": "中序遍历", "kind": "concept" },
    { "id": "level", "label": "层序遍历", "kind": "concept" },
    { "id": "dfs", "label": "DFS", "kind": "method" },
    { "id": "queue", "label": "队列", "kind": "structure" }
  ],
  "edges": [
    { "from": "preorder", "to": "dfs", "label": "属于" },
    { "from": "level", "to": "queue", "label": "依赖" }
  ],
  "focus_nodes": ["preorder", "level"],
  "reading_hint": "重点看前序遍历与 DFS 的关系，以及层序遍历为什么依赖队列。"
}
```

要求：

- 第一版允许文本图、结构图数据或 Mermaid-friendly 数据
- 必须有 `reading_hint`
- 不要只返回一段 SVG 或图片地址，前端需要结构数据

## 4.3 练习题卡 `practice_set`

角色：

- 行动卡

建议 `body`：

```json
{
  "body_type": "practice_set_body",
  "goal": "先用 2 道小题确认你是否真正区分了前序遍历和层序遍历。",
  "difficulty": "foundation",
  "questions": [
    {
      "question_id": "q_tree_001",
      "type": "single_answer",
      "prompt": "给定二叉树 A(B, C)，它的前序遍历结果是什么？",
      "options": ["B A C", "A B C", "A C B"],
      "answer": "A B C",
      "hint": "想一想当前节点什么时候先被访问。"
    },
    {
      "question_id": "q_tree_002",
      "type": "short_answer",
      "prompt": "为什么层序遍历通常使用队列？",
      "hint": "想一想一层节点为什么要先进先出。"
    }
  ],
  "success_criteria": "你能说清顺序差异，并能解释队列和层次扩展的关系。",
  "next_bridge": "做完后再看代码演示卡，把遍历顺序落到实现。"
}
```

要求：

- 第一版每张练习题卡建议 2-4 题
- 必须有 `goal`
- 必须有 `success_criteria`

## 4.4 代码演示卡 `code_demo`

角色：

- 落地卡

建议 `body`：

```json
{
  "body_type": "code_demo_body",
  "language": "cpp",
  "scenario": "用最小递归模板实现前序遍历。",
  "snippet": "void preorder(TreeNode* root) {\n  if (!root) return;\n  visit(root);\n  preorder(root->left);\n  preorder(root->right);\n}",
  "line_notes": [
    {
      "line_ref": "visit(root);",
      "note": "这行决定了它是前序，而不是中序或后序。"
    }
  ],
  "implementation_focus": [
    "递归出口",
    "visit 出现的位置",
    "左右子树调用顺序"
  ],
  "common_bug": "把 visit 放到两个递归调用之间会变成中序遍历。",
  "next_bridge": "如果这里已经看懂，可以回到练习题卡再做一道代码判断题。"
}
```

要求：

- 只展示关键片段，不做大代码编辑器
- 必须有 `implementation_focus`
- 必须指出至少一个 `common_bug`

## 4.5 学习路径卡 `learning_path`

角色：

- 结构层

说明：

- 它不只是一张普通卡
- 它既要能在首页总览里完整出现，也要能在阶段里轻量引用

建议 `body`：

```json
{
  "body_type": "learning_path_body",
  "path_title": "先分清遍历类型，再动手写，再做判断题巩固",
  "estimated_total_time": "18 分钟",
  "current_stage_index": 1,
  "stages": [
    {
      "stage_id": "stage_1_foundation",
      "label": "理解遍历差异",
      "status": "current",
      "goal": "先分清前序遍历和层序遍历的本质区别"
    },
    {
      "stage_id": "stage_2_practice",
      "label": "做题验证",
      "status": "upcoming",
      "goal": "通过 2-3 道题确认你不再混淆"
    },
    {
      "stage_id": "stage_3_implementation",
      "label": "落到代码",
      "status": "upcoming",
      "goal": "把遍历顺序落实到递归实现"
    }
  ],
  "first_action": "先读讲解卡，再看知识图。",
  "why_this_order": "你当前的问题首先是概念混淆，不是代码技巧不足。"
}
```

要求：

- 必须有 `current_stage_index`
- 必须有 `why_this_order`
- 必须支持“首页完整视图”和“阶段轻量视图”两种渲染

## 5. 前端渲染要求

### 5.1 最低共用能力

所有卡片都必须支持：

- 标题
- 副标题
- 状态
- 简短依据摘要
- 展开/收起
- 失败态
- 补全动作

### 5.2 类型差异要点

- 讲解卡：正文和关键点最重要
- 知识图卡：结构数据最重要
- 练习题卡：行动按钮和题目列表最重要
- 代码演示卡：代码片段和注释最重要
- 学习路径卡：阶段序列和当前位置最重要

## 6. 生成端输出要求

后端在生成卡片时必须保证：

1. 外壳字段完整
2. `body_type` 与 `card_type` 一致
3. `citations` 至少包含 1 条
4. `source_snapshot_ids` 必须来自冻结快照
5. `next_bridge` 或等价引导字段尽量存在，帮助阶段衔接

## 7. 示例：同阶段卡片组合

```json
{
  "stage_id": "stage_1_foundation",
  "cards": [
    {
      "card_type": "learning_path",
      "priority": "structural",
      "default_expanded": false
    },
    {
      "card_type": "concept_explainer",
      "priority": "primary",
      "default_expanded": true
    },
    {
      "card_type": "knowledge_map",
      "priority": "secondary",
      "default_expanded": false
    },
    {
      "card_type": "practice_set",
      "priority": "action",
      "default_expanded": true
    },
    {
      "card_type": "code_demo",
      "priority": "implementation",
      "default_expanded": false
    }
  ]
}
```

## 8. 第一版不建议加入的字段

- 不要先加评论系统字段
- 不要先加分享协作字段
- 不要先加复杂评分体系
- 不要先加富文本编辑状态
- 不要先加多语言代码块切换列表

第一版要先把“能生成、能展示、能解释、能补全”做稳。

## 9. 下一步建议

这份 schema 定完后，最自然的下一步有两个：

1. 反推前端组件树
2. 反推后端生成协议

如果只能先做一个，建议先做：

- 前端组件树

因为页面骨架、卡片层级和字段结构现在都已经比较稳定了。

