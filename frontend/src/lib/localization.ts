import type { CardStatus, CardType, KnowledgeMapNodeKind, RunStatus } from "@/src/lib/types";

import type { TopicKey } from "@/src/lib/knowledge-map";

export function getKnowledgeMapKindLabel(kind: KnowledgeMapNodeKind): string {
  switch (kind) {
    case "concept":
      return "概念";
    case "method":
      return "方法";
    default:
      return kind;
  }
}

export function getKnowledgeMapTopicLabel(topic: TopicKey): string {
  switch (topic) {
    case "tree":
      return "树";
    case "graph":
      return "图";
    case "sorting":
      return "排序";
    default:
      return "其他";
  }
}

export function getCardTypeLabel(cardType: CardType): string {
  switch (cardType) {
    case "concept_explainer":
      return "概念讲解";
    case "knowledge_map":
      return "知识图谱";
    case "practice_set":
      return "练习题";
    case "code_demo":
      return "代码演示";
    case "learning_path":
      return "学习路径";
    case "extension_reading":
      return "延伸阅读";
    case "project_brief":
      return "项目任务";
    case "media_asset":
      return "媒体材料";
    default:
      return cardType;
  }
}

export function getCardStatusLabel(status: CardStatus): string {
  switch (status) {
    case "pending":
      return "待生成";
    case "streaming":
      return "生成中";
    case "ready":
      return "已完成";
    case "partial":
      return "部分完成";
    case "failed":
      return "生成失败";
    default:
      return status;
  }
}

export function getRunStatusLabel(status: RunStatus | string): string {
  switch (status) {
    case "pending":
      return "待开始";
    case "streaming":
      return "进行中";
    case "completed":
      return "已完成";
    case "partial_completed":
      return "部分完成";
    case "failed":
      return "失败";
    case "cancelling":
      return "取消中";
    case "cancelled":
      return "已取消";
    default:
      return status;
  }
}

export function getStageStatusLabel(status: string): string {
  switch (status) {
    case "current":
      return "当前阶段";
    case "upcoming":
      return "待开始";
    case "completed":
      return "已完成";
    default:
      return status;
  }
}

export function getTaskStatusLabel(status: string): string {
  switch (status) {
    case "pending":
      return "待处理";
    case "running":
      return "执行中";
    case "succeeded":
      return "已成功";
    case "completed":
      return "已完成";
    case "failed":
      return "失败";
    case "cancelled":
      return "已取消";
    default:
      return status;
  }
}

const PROFILE_FIELD_LABELS: Record<string, string> = {
  major_background: "专业背景",
  learning_goal: "学习目标",
  knowledge_foundation: "知识基础",
  weak_topics: "薄弱主题",
  cognitive_style: "认知风格",
  resource_preference: "资源偏好",
  common_mistakes: "常见错误",
  time_budget: "时间预算",
};

const PROFILE_SOURCE_LABELS: Record<string, string> = {
  followup: "追问更新",
  create_run: "创建任务",
  assessment_recomputed: "评估重算",
  create_run_service: "创建任务",
};

const PROFILE_VALUE_LABELS: Record<string, string> = {
  computer_science: "计算机专业",
  unknown: "暂未提供",
  final_exam: "期末复习",
  "final-exam": "期末复习",
  partial: "部分掌握",
  example_first: "示例优先",
  explanation: "讲解型内容",
  quiz: "测验题",
  practice: "练习题",
  "code-demo": "代码示例",
  code_demo: "代码示例",
  concept_explainer: "概念讲解",
  practice_set: "练习题",
  knowledge_map: "知识图谱",
  appropriate: "合适",
  too_easy: "偏简单",
  too_hard: "偏困难",
  "7_days": "7 天",
  tree: "树",
  graph: "图",
  sorting: "排序",
  ready: "已就绪",
  pending: "待生成",
  failed: "失败",
  low: "低",
  medium: "中",
  high: "高",
};

export function getProfileFieldLabel(field: string): string {
  return PROFILE_FIELD_LABELS[field] ?? field;
}

export function getProfileSourceLabel(source: string): string {
  return PROFILE_SOURCE_LABELS[source] ?? source;
}

export function getProfileValueLabel(value: string): string {
  return PROFILE_VALUE_LABELS[value] ?? value;
}

export function formatProfileValue(value: string | string[]): string {
  return Array.isArray(value)
    ? value.map((entry) => getProfileValueLabel(entry)).join("、")
    : getProfileValueLabel(value);
}

export function getLearningRiskLabel(value: string | null | undefined): string {
  if (!value) {
    return "待生成";
  }

  return getProfileValueLabel(value);
}

export function getDiagnosisStatusLabel(value: string | null | undefined): string {
  if (!value) {
    return "暂无";
  }

  switch (value) {
    case "ready":
      return "已完成";
    case "pending":
      return "生成中";
    case "failed":
      return "失败";
    default:
      return getProfileValueLabel(value);
  }
}
