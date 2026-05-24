import "@testing-library/jest-dom/vitest";
import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { LearnerProfilePage } from "@/src/components/profile/LearnerProfilePage";
import type { AssessmentSummary, LearnerProfile } from "@/src/lib/types";

const learnerProfile: LearnerProfile = {
  major_background: {
    value: "Computer Science",
    summary: "The learner is studying a computing-heavy major.",
  },
  learning_goal: {
    value: "final-exam",
    summary: "The immediate goal is final exam preparation.",
  },
  knowledge_foundation: {
    value: "partial",
    summary: "Core ideas are familiar but not stable under pressure.",
  },
  weak_topics: {
    value: ["tree", "graph"],
    summary: "Trees and graphs are the current weak spots.",
  },
  cognitive_style: {
    value: "example_first",
    summary: "The learner benefits from examples before abstraction.",
  },
  resource_preference: {
    value: ["explanation", "code-demo"],
    summary: "Written explanations and code demos are preferred.",
  },
  time_budget: {
    value: "7_days",
    summary: "The learner is optimizing for a one-week plan.",
  },
  last_updated_at: "2026-05-22T09:00:00Z",
};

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

describe("LearnerProfilePage", () => {
  it("renders the six core learner profile dimensions", () => {
    render(
      <LearnerProfilePage
        learnerProfile={learnerProfile}
        history={[]}
        assessment={null}
        runId="run_profile_001"
      />,
    );

    expect(screen.getByRole("heading", { name: /learner profile/i })).toBeInTheDocument();
    expect(screen.getByText(/dynamic learning dossier/i)).toBeInTheDocument();
    expect(screen.getByText(/feedback updates/i)).toBeInTheDocument();
    expect(screen.getByText(/run_profile_001/i)).toBeInTheDocument();
    expect(screen.getByText(/computer science/i)).toBeInTheDocument();
    expect(screen.getByText(/final-exam/i)).toBeInTheDocument();
    expect(screen.getByText(/partial/i)).toBeInTheDocument();
    expect(screen.getByText(/tree, graph/i)).toBeInTheDocument();
    expect(screen.getByText(/example_first/i)).toBeInTheDocument();
    expect(screen.getByText(/explanation, code-demo/i)).toBeInTheDocument();
  });

  it("shows a friendly empty state when no profile is available", () => {
    render(<LearnerProfilePage history={[]} learnerProfile={null} assessment={null} runId="run_profile_002" />);

    expect(screen.getByText(/learner profile is not available yet/i)).toBeInTheDocument();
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

    expect(screen.getByText(/learning effect assessment/i)).toBeInTheDocument();
    expect(screen.getByText(/knowledge mastery/i)).toBeInTheDocument();
    expect(screen.getByText(/0.72/i)).toBeInTheDocument();
    expect(screen.getByText(/the learner is improving but still unstable on graph practice/i)).toBeInTheDocument();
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

    expect(screen.getByText(/learning effect assessment/i)).toBeInTheDocument();
    expect(screen.getByText(/diagnosis pending/i)).toBeInTheDocument();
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

    expect(screen.getByRole("heading", { name: /resource feedback/i })).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: /submit feedback/i }));
    expect(onSubmitFeedback).toHaveBeenCalledTimes(1);
  });
});
