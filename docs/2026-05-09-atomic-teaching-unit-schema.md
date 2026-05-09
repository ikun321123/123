# 数据结构原子教学单元 Schema

日期：2026-05-09
状态：READY
适用范围：第一版 `树 / 图 / 排序` 三个主题

## 1. 目标

这份文档定义第一版知识库的最小可用原子单元结构，服务于：

- 独立检索服务的混合检索
- `run` 的检索快照冻结
- 学习骨架生成
- 5 类资源卡片的引用与溯源

它不是课程全文格式，而是面向教学型 `RAG` 的结构化知识单元格式。

## 2. 设计原则

### 2.1 单元要小，但不能碎

一个单元应该回答一个明确教学问题，例如：

- “二叉树前序遍历是什么”
- “BFS 和 DFS 容易混在哪里”
- “快速排序最坏情况为什么退化”

不应该大到一整章，也不应该小到只剩一句定义。

### 2.2 单元必须可重组

同一批单元要能被不同 agent 重组成：

- 讲解卡
- 知识图
- 练习题
- 代码演示
- 学习路径

### 2.3 单元必须可过滤

每个单元都要带稳定元数据，支持：

- 主题过滤
- 难度过滤
- 资源类型过滤
- 先修关系过滤
- 易错点检索

### 2.4 单元必须可引用

每个单元都必须有稳定 `unit_id` 和 `version`，方便：

- 冻结检索快照
- 资源卡片引用来源
- 局部重试时保持一致
- 后续答辩解释“为什么生成这份学习包”

## 3. 统一 Schema

建议每个原子教学单元都符合下面这个 JSON 结构：

```json
{
  "unit_id": "tree-preorder-definition-v1",
  "version": "2026-05-09.1",
  "topic": "tree",
  "subtopic": "binary-tree-traversal",
  "concept": "preorder-traversal",
  "unit_type": "concept",
  "title": "二叉树前序遍历的定义与访问顺序",
  "summary": "解释前序遍历的访问规则、典型递归写法和常见理解误区。",
  "difficulty": "foundation",
  "goal_tags": ["final-exam", "basic-repair", "coding-practice"],
  "resource_affinity": ["explanation", "knowledge-map", "code-demo", "quiz"],
  "prerequisites": ["tree-basic-structure", "recursion-basic"],
  "related_concepts": ["inorder-traversal", "postorder-traversal", "dfs"],
  "misconceptions": [
    "把前序遍历和层序遍历混淆",
    "知道顺序是根左右，但不会把它落实到代码递归结构"
  ],
  "content": {
    "explanation": "前序遍历按照 根 -> 左子树 -> 右子树 的顺序访问节点......",
    "key_points": [
      "访问当前节点发生在递归进入子树之前",
      "递归写法和显式栈写法都属于 DFS 思路"
    ],
    "example": "对于 A(B, C)，前序遍历结果为 A B C",
    "code_reference": {
      "language": "cpp",
      "snippet": "void preorder(TreeNode* root) { ... }"
    }
  },
  "pedagogy": {
    "why_it_matters": "这是树遍历、递归和后续很多树题的基础入口。",
    "when_to_use": "当题目要求按根节点优先访问，或需要先处理当前节点信息时。",
    "diagnostic_signals": [
      "学生能背顺序，但无法写出递归出口",
      "学生把遍历结果和树结构画图对不上"
    ]
  },
  "retrieval": {
    "keywords": ["前序遍历", "preorder", "树遍历", "根左右"],
    "embedding_text": "二叉树前序遍历 根左右 递归 DFS 显式栈 访问顺序",
    "filters": {
      "course": "data-structures",
      "language": ["cpp", "python"],
      "phase": ["foundation", "repair"]
    }
  },
  "source": {
    "source_type": "course-note",
    "source_title": "数据结构课程树章节整理",
    "source_section": "2.3 二叉树遍历",
    "source_ref": "tree-notes-2.3"
  },
  "quality": {
    "review_status": "approved",
    "reviewed_by": "human",
    "fact_confidence": 0.95
  }
}
```

## 4. 字段解释

### 4.1 标识字段

- `unit_id`
  - 全局唯一
  - 推荐格式：`<topic>-<concept>-<variant>-v<version>`

- `version`
  - 知识单元版本号
  - 用于检索快照冻结与回放

### 4.2 主题字段

- `topic`
  - 第一版只允许：`tree`、`graph`、`sorting`

- `subtopic`
  - 例如：
    - `binary-tree-traversal`
    - `graph-traversal`
    - `comparison-sorting`

- `concept`
  - 更细的知识点名
  - 例如：
    - `preorder-traversal`
    - `bfs-vs-dfs`
    - `quick-sort-partition`

### 4.3 单元类型字段

- `unit_type`
  - 推荐固定枚举：
    - `concept`
    - `misconception`
    - `worked-example`
    - `code-pattern`
    - `exercise`
    - `comparison`

第一版最值得优先做的是：

- `concept`
- `misconception`
- `code-pattern`
- `exercise`

### 4.4 教学难度字段

- `difficulty`
  - 推荐固定枚举：
    - `foundation`
    - `intermediate`
    - `advanced`

### 4.5 任务目标字段

- `goal_tags`
  - 描述这个单元更适合服务哪些学习目标
  - 推荐第一版固定值：
    - `final-exam`
    - `basic-repair`
    - `coding-practice`
    - `interview`

### 4.6 资源亲和字段

- `resource_affinity`
  - 指这个单元最适合被哪些资源卡片引用
  - 推荐固定值：
    - `explanation`
    - `knowledge-map`
    - `quiz`
    - `code-demo`
    - `learning-path`

### 4.7 依赖关系字段

- `prerequisites`
  - 先修单元或先修概念

- `related_concepts`
  - 相关但不一定是先修的知识点

### 4.8 易错点字段

- `misconceptions`
  - 一组简洁、可检索的错误表述
  - 这是教学型 `RAG` 的关键字段，不要省

### 4.9 主内容字段

- `content.explanation`
- `content.key_points`
- `content.example`
- `content.code_reference`

这些字段既服务检索，也服务资源生成。

### 4.10 教学信号字段

- `pedagogy.why_it_matters`
- `pedagogy.when_to_use`
- `pedagogy.diagnostic_signals`

这组字段非常重要，因为它们能直接提升：

- 学习路径生成质量
- 练习题推荐针对性
- 个性化画像到知识点映射的解释力

### 4.11 检索字段

- `retrieval.keywords`
- `retrieval.embedding_text`
- `retrieval.filters`

不要把原文全文直接当 embedding 输入。  
建议专门构造一个教学导向的 `embedding_text`，把：

- 主题词
- 同义词
- 典型混淆点
- 代码关键词
- 使用场景

压成一段短文本。

## 5. 第一版 topic 枚举建议

### 5.1 树

建议优先覆盖：

- `tree-basic-structure`
- `binary-tree-traversal`
- `tree-recursion`
- `binary-search-tree-basic`
- `heap-basic`

### 5.2 图

建议优先覆盖：

- `graph-representation`
- `graph-traversal`
- `bfs-vs-dfs`
- `topological-sort-basic`
- `shortest-path-intuition`

第一版可以先不做完整最短路算法细节，但可以保留“直觉层”单元。

### 5.3 排序

建议优先覆盖：

- `sorting-complexity-view`
- `bubble-insertion-selection-compare`
- `merge-sort-basic`
- `quick-sort-partition`
- `sorting-stability`

## 6. 第一版最小单元类型配比

每个主题建议至少准备：

- `concept` x 6
- `misconception` x 4
- `code-pattern` x 4
- `exercise` x 4
- `comparison` x 2

三大主题合计大约：

- 48 到 60 个单元

这个规模足够支撑第一版检索、学习骨架和 5 类资源生成，不会太小，也不会一上来就失控。

## 7. 三个具体样例

### 7.1 树：概念型单元

```json
{
  "unit_id": "tree-preorder-traversal-concept-v1",
  "version": "2026-05-09.1",
  "topic": "tree",
  "subtopic": "binary-tree-traversal",
  "concept": "preorder-traversal",
  "unit_type": "concept",
  "title": "二叉树前序遍历",
  "summary": "说明前序遍历的访问顺序、递归结构和典型用途。",
  "difficulty": "foundation",
  "goal_tags": ["final-exam", "basic-repair", "coding-practice"],
  "resource_affinity": ["explanation", "knowledge-map", "code-demo", "quiz"],
  "prerequisites": ["tree-basic-structure", "recursion-basic"],
  "related_concepts": ["inorder-traversal", "postorder-traversal", "dfs"],
  "misconceptions": [
    "把前序遍历和层序遍历混淆",
    "知道顺序但不会写递归出口"
  ]
}
```

### 7.2 图：易错点单元

```json
{
  "unit_id": "graph-bfs-dfs-misconception-v1",
  "version": "2026-05-09.1",
  "topic": "graph",
  "subtopic": "graph-traversal",
  "concept": "bfs-vs-dfs",
  "unit_type": "misconception",
  "title": "BFS 和 DFS 的常见混淆点",
  "summary": "区分两者在访问顺序、数据结构和适用题型上的差异。",
  "difficulty": "foundation",
  "goal_tags": ["final-exam", "basic-repair", "interview"],
  "resource_affinity": ["explanation", "quiz", "learning-path"],
  "prerequisites": ["graph-representation", "queue-basic", "stack-basic"],
  "related_concepts": ["shortest-path-intuition", "tree-level-order"],
  "misconceptions": [
    "认为 BFS 和 DFS 只是代码写法不同，本质没差别",
    "把 BFS 的队列和 DFS 的递归栈混用"
  ]
}
```

### 7.3 排序：代码模式单元

```json
{
  "unit_id": "sorting-quick-sort-partition-code-v1",
  "version": "2026-05-09.1",
  "topic": "sorting",
  "subtopic": "comparison-sorting",
  "concept": "quick-sort-partition",
  "unit_type": "code-pattern",
  "title": "快速排序的 partition 模式",
  "summary": "说明 partition 的核心循环、基准选择和边界处理。",
  "difficulty": "intermediate",
  "goal_tags": ["coding-practice", "interview", "final-exam"],
  "resource_affinity": ["code-demo", "quiz", "explanation"],
  "prerequisites": ["sorting-complexity-view", "array-pointer-scan"],
  "related_concepts": ["merge-sort-basic", "sorting-stability"],
  "misconceptions": [
    "partition 后误以为左右两边已经完全有序",
    "循环边界写错导致死循环或越界"
  ]
}
```

## 8. 入库建议

第一版不要直接把教材整章灌进去。  
建议采用下面这个入库流程：

1. 先按 `树 / 图 / 排序` 分主题
2. 每个主题人工整理出知识点列表
3. 每个知识点拆成多个原子教学单元
4. 补齐易错点、先修关系、关键词、代码引用
5. 统一转成 schema JSON
6. 再做 embedding 和索引

## 9. 不建议第一版做的事

- 不要先做自动化全文切片，再寄希望于后处理修正
- 不要把 `misconceptions` 省掉
- 不要只存原文，不建结构化字段
- 不要让 `resource_affinity` 为空
- 不要混用 `topic`、`concept`、`knowledge_point` 多套命名

## 10. 下一步建议

现在最自然的下一步是继续补一份：

- `树 / 图 / 排序` 的首批知识点清单

有了那份清单，后面就可以直接批量造第一版知识单元样本，开始做检索服务原型。

