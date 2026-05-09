# 数据结构首批知识点清单

日期：2026-05-09
状态：READY
适用范围：第一版 `树 / 图 / 排序`
用途：原子教学单元样本生产、知识库入库、混合检索过滤、学习骨架生成

## 1. 使用说明

这份清单不是教材目录，而是第一版知识库的“入库优先级地图”。

它服务三个目的：

1. 先确定第一版到底教什么，不教什么
2. 给原子教学单元 schema 提供具体知识点来源
3. 让后续检索服务和学习路径生成有稳定主题边界

每个知识点条目都尽量包含：

- `concept_id`
- 中文名称
- 所属 `topic`
- 所属 `subtopic`
- 优先级
- 建议优先制作的原子单元类型
- 主要用于解决什么学生问题

## 2. 第一版范围总览

### 2.1 主题范围

第一版只覆盖：

1. 树
2. 图
3. 排序

### 2.2 不纳入第一版的内容

为了避免范围失控，下面这些不作为第一批重点：

- 平衡树完整体系
- 红黑树细节证明
- 图的全套最短路算法比较
- 并查集深度优化细节
- 外部排序
- 复杂字符串算法

这些内容可以保留为后续扩展方向，但不进入第一版首批单元建设。

## 3. 树：首批知识点清单

### 3.1 目标

树主题第一版主要解决这些问题：

- 学生对树结构本身不稳
- 遍历顺序记混
- 递归遍历代码写不出来
- 二叉搜索树和普通二叉树概念混淆
- 堆和树的关系不清楚

### 3.2 知识点列表

#### T1. 树的基本结构

- `concept_id`: `tree-basic-structure`
- `topic`: `tree`
- `subtopic`: `tree-foundation`
- 优先级：P0
- 建议单元类型：
  - `concept`
  - `misconception`
  - `exercise`
- 主要解决：
  - 节点、边、根、叶子、层次、深度这些基础概念不清

#### T2. 二叉树的定义与特点

- `concept_id`: `binary-tree-basic`
- `topic`: `tree`
- `subtopic`: `tree-foundation`
- 优先级：P0
- 建议单元类型：
  - `concept`
  - `comparison`
  - `exercise`
- 主要解决：
  - 树、二叉树、满二叉树、完全二叉树概念混淆

#### T3. 二叉树前序遍历

- `concept_id`: `preorder-traversal`
- `topic`: `tree`
- `subtopic`: `binary-tree-traversal`
- 优先级：P0
- 建议单元类型：
  - `concept`
  - `code-pattern`
  - `exercise`
- 主要解决：
  - 根左右顺序理解
  - 递归写法落地

#### T4. 二叉树中序遍历

- `concept_id`: `inorder-traversal`
- `topic`: `tree`
- `subtopic`: `binary-tree-traversal`
- 优先级：P0
- 建议单元类型：
  - `concept`
  - `code-pattern`
  - `exercise`
- 主要解决：
  - 左根右顺序记忆
  - 和二叉搜索树的关系

#### T5. 二叉树后序遍历

- `concept_id`: `postorder-traversal`
- `topic`: `tree`
- `subtopic`: `binary-tree-traversal`
- 优先级：P1
- 建议单元类型：
  - `concept`
  - `code-pattern`
  - `exercise`
- 主要解决：
  - 左右根顺序
  - 适用于“先处理子问题再处理根”的题型

#### T6. 层序遍历

- `concept_id`: `level-order-traversal`
- `topic`: `tree`
- `subtopic`: `binary-tree-traversal`
- 优先级：P0
- 建议单元类型：
  - `concept`
  - `comparison`
  - `code-pattern`
- 主要解决：
  - 把层序遍历和 DFS 遍历混淆
  - 队列使用不稳

#### T7. 树遍历中的递归思维

- `concept_id`: `tree-recursion`
- `topic`: `tree`
- `subtopic`: `tree-recursion`
- 优先级：P0
- 建议单元类型：
  - `concept`
  - `misconception`
  - `code-pattern`
- 主要解决：
  - 会背遍历顺序，但不会写递归出口和递归体

#### T8. 二叉搜索树基本性质

- `concept_id`: `binary-search-tree-basic`
- `topic`: `tree`
- `subtopic`: `binary-search-tree`
- 优先级：P1
- 建议单元类型：
  - `concept`
  - `comparison`
  - `exercise`
- 主要解决：
  - 普通二叉树和 BST 的有序性区别

#### T9. 堆的基本性质

- `concept_id`: `heap-basic`
- `topic`: `tree`
- `subtopic`: `heap`
- 优先级：P1
- 建议单元类型：
  - `concept`
  - `comparison`
  - `exercise`
- 主要解决：
  - 堆和 BST、完全二叉树概念混淆

### 3.3 树主题第一批最小入库建议

建议优先做成原子教学单元的知识点：

- `tree-basic-structure`
- `binary-tree-basic`
- `preorder-traversal`
- `inorder-traversal`
- `level-order-traversal`
- `tree-recursion`

这 6 个是树主题的 P0。

## 4. 图：首批知识点清单

### 4.1 目标

图主题第一版主要解决这些问题：

- 图的表示方式不清楚
- BFS 和 DFS 总混
- 遍历过程和使用场景对不上
- 拓扑排序、最短路这些概念边界模糊

### 4.2 知识点列表

#### G1. 图的基本概念

- `concept_id`: `graph-basic-structure`
- `topic`: `graph`
- `subtopic`: `graph-foundation`
- 优先级：P0
- 建议单元类型：
  - `concept`
  - `misconception`
  - `exercise`
- 主要解决：
  - 顶点、边、无向图、有向图基础概念不清

#### G2. 图的存储表示

- `concept_id`: `graph-representation`
- `topic`: `graph`
- `subtopic`: `graph-foundation`
- 优先级：P0
- 建议单元类型：
  - `concept`
  - `comparison`
  - `code-pattern`
- 主要解决：
  - 邻接矩阵和邻接表的差异理解不清

#### G3. 广度优先搜索 BFS

- `concept_id`: `graph-bfs`
- `topic`: `graph`
- `subtopic`: `graph-traversal`
- 优先级：P0
- 建议单元类型：
  - `concept`
  - `code-pattern`
  - `exercise`
- 主要解决：
  - 队列驱动的层层扩展理解
  - 访问顺序和最短层数直觉

#### G4. 深度优先搜索 DFS

- `concept_id`: `graph-dfs`
- `topic`: `graph`
- `subtopic`: `graph-traversal`
- 优先级：P0
- 建议单元类型：
  - `concept`
  - `code-pattern`
  - `exercise`
- 主要解决：
  - 递归/栈驱动的深入搜索理解

#### G5. BFS 与 DFS 的区别

- `concept_id`: `bfs-vs-dfs`
- `topic`: `graph`
- `subtopic`: `graph-traversal`
- 优先级：P0
- 建议单元类型：
  - `comparison`
  - `misconception`
  - `exercise`
- 主要解决：
  - 访问顺序
  - 数据结构
  - 适用场景混淆

#### G6. 图遍历中的 visited 机制

- `concept_id`: `graph-visited-control`
- `topic`: `graph`
- `subtopic`: `graph-traversal`
- 优先级：P1
- 建议单元类型：
  - `concept`
  - `misconception`
  - `code-pattern`
- 主要解决：
  - 重复访问
  - 死循环
  - 标记时机错误

#### G7. 拓扑排序基础直觉

- `concept_id`: `topological-sort-basic`
- `topic`: `graph`
- `subtopic`: `directed-acyclic-graph`
- 优先级：P1
- 建议单元类型：
  - `concept`
  - `comparison`
  - `exercise`
- 主要解决：
  - DAG 场景理解
  - “先修关系”建模直觉

#### G8. 最短路径基础直觉

- `concept_id`: `shortest-path-intuition`
- `topic`: `graph`
- `subtopic`: `graph-path`
- 优先级：P2
- 建议单元类型：
  - `concept`
  - `comparison`
- 主要解决：
  - 为什么 BFS 有时天然能给最短层数
  - 最短路问题和一般遍历问题的边界

### 4.3 图主题第一批最小入库建议

建议优先做成原子教学单元的知识点：

- `graph-basic-structure`
- `graph-representation`
- `graph-bfs`
- `graph-dfs`
- `bfs-vs-dfs`

这 5 个是图主题的 P0。

## 5. 排序：首批知识点清单

### 5.1 目标

排序主题第一版主要解决这些问题：

- 常见排序方法记不住区别
- 复杂度和适用场景对不上
- 快速排序的 partition 容易写错
- 稳定性概念模糊

### 5.2 知识点列表

#### S1. 排序问题的基本视角

- `concept_id`: `sorting-complexity-view`
- `topic`: `sorting`
- `subtopic`: `sorting-foundation`
- 优先级：P0
- 建议单元类型：
  - `concept`
  - `comparison`
- 主要解决：
  - 时间复杂度、空间复杂度、稳定性这些评价维度混乱

#### S2. 冒泡排序

- `concept_id`: `bubble-sort-basic`
- `topic`: `sorting`
- `subtopic`: `comparison-sorting`
- 优先级：P1
- 建议单元类型：
  - `concept`
  - `code-pattern`
  - `exercise`
- 主要解决：
  - 相邻交换思路
  - 最基础排序直觉

#### S3. 插入排序

- `concept_id`: `insertion-sort-basic`
- `topic`: `sorting`
- `subtopic`: `comparison-sorting`
- 优先级：P1
- 建议单元类型：
  - `concept`
  - `comparison`
  - `code-pattern`
- 主要解决：
  - 局部有序时的优势

#### S4. 选择排序

- `concept_id`: `selection-sort-basic`
- `topic`: `sorting`
- `subtopic`: `comparison-sorting`
- 优先级：P2
- 建议单元类型：
  - `concept`
  - `comparison`
- 主要解决：
  - 和冒泡、插入排序的差异

#### S5. 归并排序基础

- `concept_id`: `merge-sort-basic`
- `topic`: `sorting`
- `subtopic`: `comparison-sorting`
- 优先级：P0
- 建议单元类型：
  - `concept`
  - `code-pattern`
  - `exercise`
- 主要解决：
  - 分治思维
  - 合并过程
  - 递归排序结构

#### S6. 快速排序基础

- `concept_id`: `quick-sort-basic`
- `topic`: `sorting`
- `subtopic`: `comparison-sorting`
- 优先级：P0
- 建议单元类型：
  - `concept`
  - `comparison`
  - `exercise`
- 主要解决：
  - 快排整体思路
  - 分治与基准划分

#### S7. 快速排序的 partition

- `concept_id`: `quick-sort-partition`
- `topic`: `sorting`
- `subtopic`: `comparison-sorting`
- 优先级：P0
- 建议单元类型：
  - `code-pattern`
  - `misconception`
  - `exercise`
- 主要解决：
  - 指针移动
  - 边界条件
  - 死循环和越界问题

#### S8. 排序稳定性

- `concept_id`: `sorting-stability`
- `topic`: `sorting`
- `subtopic`: `sorting-foundation`
- 优先级：P1
- 建议单元类型：
  - `concept`
  - `comparison`
- 主要解决：
  - “排完序都一样”这种误解
  - 不同排序在业务场景中的差别

#### S9. 不同排序方法比较

- `concept_id`: `sorting-algorithm-compare`
- `topic": "sorting",
- `subtopic`: `sorting-foundation`
- 优先级：P0
- 建议单元类型：
  - `comparison`
  - `exercise`
- 主要解决：
  - 复杂度、稳定性、适用场景的横向比较

### 5.3 排序主题第一批最小入库建议

建议优先做成原子教学单元的知识点：

- `sorting-complexity-view`
- `merge-sort-basic`
- `quick-sort-basic`
- `quick-sort-partition`
- `sorting-algorithm-compare`

这 5 个是排序主题的 P0。

## 6. 建议的首批单元生产顺序

### 第 1 批：最小闭环知识点

优先做这些：

- 树：
  - `tree-basic-structure`
  - `preorder-traversal`
  - `level-order-traversal`
  - `tree-recursion`
- 图：
  - `graph-representation`
  - `graph-bfs`
  - `graph-dfs`
  - `bfs-vs-dfs`
- 排序：
  - `sorting-complexity-view`
  - `merge-sort-basic`
  - `quick-sort-partition`
  - `sorting-algorithm-compare`

这 12 个知识点足够支持第一条检索链路和最初的学习包样例。

### 第 2 批：补齐比较与易错点

继续补：

- `binary-tree-basic`
- `inorder-traversal`
- `graph-basic-structure`
- `graph-visited-control`
- `quick-sort-basic`
- `sorting-stability`

### 第 3 批：补齐扩展理解

再补：

- `binary-search-tree-basic`
- `heap-basic`
- `topological-sort-basic`
- `bubble-sort-basic`
- `insertion-sort-basic`

## 7. 每个知识点建议产出的原子单元数

第一版不要求每个知识点一次做全。

建议配比：

- P0 知识点：
  - `concept` x 1
  - `misconception` x 1
  - `code-pattern` x 1（如果适用）
  - `exercise` x 1
  - `comparison` x 1（如果适用）

- P1 知识点：
  - `concept` x 1
  - `misconception` 或 `exercise` 选 1

- P2 知识点：
  - 先只做 `concept`

这样第一版能比较快形成一批“有结构、有对比、有易错点”的知识单元，而不是只有定义。

## 8. 最适合拿来做首个 Demo 的学生问题

为了后面打样检索效果，建议优先围绕这些学生输入准备首批单元：

1. “我树的遍历总是记混，不会写代码。”
2. “我图里的 BFS 和 DFS 总是分不清。”
3. “我知道快排和归并，但做题时不会选，也不会写 partition。”

如果这 3 类输入能打通，第一版学习包的代表性就够强。

## 9. 下一步建议

现在最自然的下一步是继续补一份：

- 首批原子教学单元样本数据

最推荐的顺序是：

1. 先为第 1 批 12 个知识点各写 1 个 `concept` 单元
2. 再给其中最关键的 6 个知识点补 `misconception`
3. 再补 `code-pattern` 和 `exercise`

这样很快就能得到一版可检索、可生成、可演示的初始知识库。

