import "@testing-library/jest-dom/vitest";
import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { ProfileRadarChart } from "./ProfileRadarChart";
import type { LearnerProfile } from "@/src/lib/types";

const learnerProfile: LearnerProfile = {
  major_background: { value: "Computer science" },
  learning_goal: { value: "Final exam review" },
  knowledge_foundation: { value: "Partial mastery" },
  weak_topics: { value: ["tree", "graph"] },
  cognitive_style: { value: "Example first" },
  resource_preference: { value: ["explanation", "practice"] },
  time_budget: { value: "7 days" },
};

describe("ProfileRadarChart", () => {
  it("renders a graphical learner profile overview", () => {
    render(<ProfileRadarChart learnerProfile={learnerProfile} />);

    expect(screen.getByRole("img", { name: "Learner profile graphical overview" })).toBeInTheDocument();
    expect(screen.getByText("Learning goal")).toBeInTheDocument();
    expect(screen.getByText("Weak topics")).toBeInTheDocument();
    expect(screen.getByText("Resource fit")).toBeInTheDocument();
  });
});
