import "@testing-library/jest-dom/vitest";
import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { LearnerProfilePage } from "@/src/components/profile/LearnerProfilePage";
import type { AssessmentSummary, LearnerProfile } from "@/src/lib/types";

const learnerProfile: LearnerProfile = {
  major_background: {
    value: "computer_science",
    summary: "该学生具备较强的计算机专业背景。",
  },
  learning_goal: {
    value: "final-exam",
    summary: "当前阶段目标是完成期末复习准备。",
  },
  knowledge_foundation: {
    value: "partial",
    summary: "核心概念有印象，但在考试压力下不够稳定。",
  },
  weak_topics: {
    value: ["tree", "graph"],
    summary: "树和图是当前最主要的薄弱点。",
  },
  cognitive_style: {
    value: "example_first",
    summary: "更适合先看例子，再理解抽象概念。",
  },
  resource_preference: {
    value: ["explanation", "code-demo"],
    summary: "更偏好文字讲解和代码示例。",
  },
  time_budget: {
    value: "7_days",
    summary: "当前希望在一周内完成复习。",
  },
  last_updated_at: "2026-05-22T09:00:00Z",
};

const readyAssessment: AssessmentSummary = {
  knowledge_mastery: 0.72,
  resource_fit_score: 0.81,
  learning_risk_level: "中",
  weak_knowledge_tags: ["图"],
  recommended_resource_types: ["practice_set"],
  recommended_plan_adjustments: ["增加一轮图相关的针对性练习"],
  diagnosis_status: "ready",
  llm_diagnosis: "学生正在进步，但图相关练习的稳定性仍然不足。",
  adjustment_rationale: "近期表现有起伏，因此仍需要更聚焦的图主题练习。",
  student_facing_summary: "你已经在进步，接下来建议再完成一轮图主题练习。",
  updated_at: "2026-05-23T10:00:00Z",
};

const pendingAssessment: AssessmentSummary = {
  knowledge_mastery: 0.55,
  resource_fit_score: 0.7,
  learning_risk_level: "中",
  weak_knowledge_tags: ["树"],
  recommended_resource_types: ["concept_explainer"],
  recommended_plan_adjustments: ["先回顾树相关讲解，再进入下一轮练习"],
  diagnosis_status: "pending",
  llm_diagnosis: null,
  adjustment_rationale: null,
  student_facing_summary: null,
  updated_at: "2026-05-23T10:05:00Z",
};

describe("LearnerProfilePage", () => {
  it("renders the core learner profile dimensions", () => {
    render(
      <LearnerProfilePage
        learnerProfile={learnerProfile}
        history={[]}
        assessment={null}
        runId="run_profile_001"
      />,
    );

    expect(screen.getByRole("heading", { name: "学习者画像" })).toBeInTheDocument();
    expect(screen.getByText(/动态学习档案/i)).toBeInTheDocument();
    expect(screen.getByText(/反馈更新次数/i)).toBeInTheDocument();
    expect(screen.getByText(/run_profile_001/i)).toBeInTheDocument();
    expect(screen.getByRole("heading", { name: "计算机专业" })).toBeInTheDocument();
    expect(screen.getByRole("heading", { name: "期末复习" })).toBeInTheDocument();
    expect(screen.getByText(/部分掌握/i)).toBeInTheDocument();
    expect(screen.getByText(/树、图/i)).toBeInTheDocument();
    expect(screen.getByText(/示例优先/i)).toBeInTheDocument();
    expect(screen.getByText(/讲解型内容、代码示例/i)).toBeInTheDocument();
    expect(screen.getByText(/7 天/i)).toBeInTheDocument();
  });

  it("shows a friendly empty state when no profile is available", () => {
    render(<LearnerProfilePage history={[]} learnerProfile={null} assessment={null} runId="run_profile_002" />);

    expect(screen.getByText(/学习者画像暂未生成/i)).toBeInTheDocument();
  });

  it("renders the assessment section when assessment data is available", () => {
    render(
      <LearnerProfilePage
        learnerProfile={learnerProfile}
        history={[]}
        assessment={readyAssessment}
        runId="run_profile_003"
      />,
    );

    expect(screen.getByText(/学习效果评估/i)).toBeInTheDocument();
    expect(screen.getByText(/知识掌握度/i)).toBeInTheDocument();
    expect(screen.getByText(/0.72/i)).toBeInTheDocument();
    expect(screen.getByText(/学生正在进步，但图相关练习的稳定性仍然不足/i)).toBeInTheDocument();
  });

  it("renders rule scores even when diagnosis is pending", () => {
    render(
      <LearnerProfilePage
        learnerProfile={learnerProfile}
        history={[]}
        assessment={pendingAssessment}
        runId="run_profile_004"
      />,
    );

    expect(screen.getByText(/学习效果评估/i)).toBeInTheDocument();
    expect(screen.getByText(/诊断生成中/i)).toBeInTheDocument();
    expect(screen.getByText(/0.55/i)).toBeInTheDocument();
  });

  it("renders a feedback form when a submit handler is provided", () => {
    const onSubmitFeedback = vi.fn(async () => {});

    render(
      <LearnerProfilePage
        learnerProfile={learnerProfile}
        history={[]}
        assessment={readyAssessment}
        onSubmitFeedback={onSubmitFeedback}
        runId="run_profile_005"
      />,
    );

    expect(screen.getByRole("heading", { name: /资源反馈/i })).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: /提交反馈/i }));
    expect(onSubmitFeedback).toHaveBeenCalledTimes(1);
  });
});
