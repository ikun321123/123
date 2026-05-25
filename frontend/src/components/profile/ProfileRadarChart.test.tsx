import "@testing-library/jest-dom/vitest";
import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { ProfileRadarChart } from "./ProfileRadarChart";
import type { LearnerProfile } from "@/src/lib/types";

const learnerProfile: LearnerProfile = {
  major_background: { value: "computer_science" },
  learning_goal: { value: "final-exam" },
  knowledge_foundation: { value: "partial" },
  weak_topics: { value: ["tree", "graph"] },
  cognitive_style: { value: "example_first" },
  resource_preference: { value: ["explanation", "practice"] },
  time_budget: { value: "7_days" },
};

describe("ProfileRadarChart", () => {
  it("renders a graphical learner profile overview", () => {
    render(<ProfileRadarChart learnerProfile={learnerProfile} />);

    expect(screen.getByRole("img", { name: "学习者画像图形总览" })).toBeInTheDocument();
    expect(screen.getByText("学习目标")).toBeInTheDocument();
    expect(screen.getByText("薄弱主题")).toBeInTheDocument();
    expect(screen.getByText("资源偏好")).toBeInTheDocument();
  });
});
