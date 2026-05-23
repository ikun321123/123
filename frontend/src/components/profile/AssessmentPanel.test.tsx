import "@testing-library/jest-dom/vitest";
import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { AssessmentPanel } from "@/src/components/profile/AssessmentPanel";
import type { AssessmentSummary } from "@/src/lib/types";

const readyAssessment: AssessmentSummary = {
  knowledge_mastery: 0.72,
  resource_fit_score: 0.81,
  learning_risk_level: "medium",
  weak_knowledge_tags: ["graph"],
  recommended_resource_types: ["practice_set"],
  recommended_plan_adjustments: ["Add one more graph practice round"],
  diagnosis_status: "ready",
  llm_diagnosis: "The learner is improving but still unstable on graph practice.",
  adjustment_rationale: "Recent performance is mixed, so targeted practice is still helpful.",
  student_facing_summary: "You are making progress and should do one more graph-focused practice set.",
  updated_at: "2026-05-23T10:00:00Z",
};

const pendingAssessment: AssessmentSummary = {
  knowledge_mastery: 0.55,
  resource_fit_score: 0.7,
  learning_risk_level: "medium",
  weak_knowledge_tags: ["tree"],
  recommended_resource_types: ["concept_explainer"],
  recommended_plan_adjustments: ["Review the tree explainer before the next practice set"],
  diagnosis_status: "pending",
  llm_diagnosis: null,
  adjustment_rationale: null,
  student_facing_summary: null,
  updated_at: "2026-05-23T10:05:00Z",
};

describe("AssessmentPanel", () => {
  it("renders ready assessment metrics and diagnosis", () => {
    render(<AssessmentPanel assessment={readyAssessment} />);

    expect(screen.getByText(/knowledge mastery/i)).toBeInTheDocument();
    expect(screen.getByText(/0.72/i)).toBeInTheDocument();
    expect(screen.getByText(/the learner is improving but still unstable on graph practice/i)).toBeInTheDocument();
    expect(screen.getByText(/add one more graph practice round/i)).toBeInTheDocument();
  });

  it("renders rule scores when diagnosis is pending", () => {
    render(<AssessmentPanel assessment={pendingAssessment} />);

    expect(screen.getByText(/diagnosis pending/i)).toBeInTheDocument();
    expect(screen.getByText(/0.55/i)).toBeInTheDocument();
    expect(screen.getByText(/review the tree explainer before the next practice set/i)).toBeInTheDocument();
  });
});
