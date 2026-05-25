import "@testing-library/jest-dom/vitest";
import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { AssessmentPanel } from "@/src/components/profile/AssessmentPanel";
import type { AssessmentSummary } from "@/src/lib/types";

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

describe("AssessmentPanel", () => {
  it("renders ready assessment metrics and diagnosis", () => {
    render(<AssessmentPanel assessment={readyAssessment} />);

    expect(screen.getByText(/知识掌握度/i)).toBeInTheDocument();
    expect(screen.getByText(/0.72/i)).toBeInTheDocument();
    expect(screen.getByText(/已完成/i)).toBeInTheDocument();
    expect(screen.getByText(/推荐资源/i)).toBeInTheDocument();
    expect(screen.getByText(/练习题/i)).toBeInTheDocument();
    expect(screen.getByText(/学生正在进步，但图相关练习的稳定性仍然不足/i)).toBeInTheDocument();
    expect(screen.getByText(/增加一轮图相关的针对性练习/i)).toBeInTheDocument();
  });

  it("renders rule scores when diagnosis is pending", () => {
    render(<AssessmentPanel assessment={pendingAssessment} />);

    expect(screen.getByText(/诊断生成中/i)).toBeInTheDocument();
    expect(screen.getByText(/0.55/i)).toBeInTheDocument();
    expect(screen.getByText(/先回顾树相关讲解，再进入下一轮练习/i)).toBeInTheDocument();
  });
});
