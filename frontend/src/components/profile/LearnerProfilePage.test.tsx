import "@testing-library/jest-dom/vitest";
import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { LearnerProfilePage } from "@/src/components/profile/LearnerProfilePage";
import type { LearnerProfile } from "@/src/lib/types";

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

describe("LearnerProfilePage", () => {
  it("renders the six core learner profile dimensions", () => {
    render(
      <LearnerProfilePage
        learnerProfile={learnerProfile}
        history={[]}
        runId="run_profile_001"
      />,
    );

    expect(screen.getByRole("heading", { name: /learner profile/i })).toBeInTheDocument();
    expect(screen.getByText(/run_profile_001/i)).toBeInTheDocument();
    expect(screen.getByText(/computer science/i)).toBeInTheDocument();
    expect(screen.getByText(/final-exam/i)).toBeInTheDocument();
    expect(screen.getByText(/partial/i)).toBeInTheDocument();
    expect(screen.getByText(/tree, graph/i)).toBeInTheDocument();
    expect(screen.getByText(/example_first/i)).toBeInTheDocument();
    expect(screen.getByText(/explanation, code-demo/i)).toBeInTheDocument();
  });

  it("shows a friendly empty state when no profile is available", () => {
    render(<LearnerProfilePage history={[]} learnerProfile={null} runId="run_profile_002" />);

    expect(screen.getByText(/learner profile is not available yet/i)).toBeInTheDocument();
  });
});
