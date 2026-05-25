import "@testing-library/jest-dom/vitest";
import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { RunCardArchive } from "./RunCardArchive";
import type { LearningPathStage, ResourceCard } from "@/src/lib/types";

const stages: LearningPathStage[] = [
  {
    stage_id: "stage_1_foundation",
    label: "Foundation",
    status: "current",
    goal: "Understand the core distinction.",
  },
  {
    stage_id: "stage_2_practice",
    label: "Practice",
    status: "upcoming",
    goal: "Validate with exercises.",
  },
];

function buildCard(overrides: Partial<ResourceCard>): ResourceCard {
  return {
    card_id: "card_1",
    run_id: "run_1",
    stage_id: "stage_1_foundation",
    card_type: "concept_explainer",
    slot_key: "concept_explainer:stage_1_foundation",
    title: "BFS and DFS core difference",
    subtitle: "Build the first concept frame.",
    status: "ready",
    priority: "primary",
    default_expanded: true,
    retryable: true,
    error: null,
    summary_tags: ["BFS", "DFS"],
    citations: [],
    source_snapshot_ids: [],
    actions: [],
    body: {
      body_type: "concept_explainer_body",
      core_explanation: {
        headline: "Layer-first and path-first thinking are different.",
        paragraphs: ["BFS usually expands by layer."],
      },
    },
    ...overrides,
  };
}

describe("RunCardArchive", () => {
  it("renders generated cards grouped by stage", () => {
    render(
      <RunCardArchive
        cardsByStage={{ stage_1_foundation: [buildCard({})] }}
        currentStage="stage_1_foundation"
        stages={stages}
      />,
    );

    expect(screen.getByRole("heading", { name: "已生成卡片归档" })).toBeInTheDocument();
    expect(screen.getByRole("tab", { name: /Foundation/ })).toBeInTheDocument();
    expect(screen.getByText("BFS and DFS core difference")).toBeInTheDocument();
    expect(screen.getByText("概念讲解")).toBeInTheDocument();
    expect(screen.getByText("已完成")).toBeInTheDocument();
    expect(screen.getByText("Layer-first and path-first thinking are different.")).toBeInTheDocument();
  });

  it("switches between stage archives", async () => {
    render(
      <RunCardArchive
        cardsByStage={{
          stage_1_foundation: [buildCard({ title: "Foundation card" })],
          stage_2_practice: [
            buildCard({
              card_id: "card_2",
              stage_id: "stage_2_practice",
              card_type: "practice_set",
              title: "Practice card",
              body: { body_type: "practice_set_body", goal: "Distinguish BFS from DFS." },
            }),
          ],
        }}
        currentStage="stage_1_foundation"
        stages={stages}
      />,
    );

    expect(screen.getByText("Foundation card")).toBeInTheDocument();
    fireEvent.click(screen.getByRole("tab", { name: /Practice/ }));
    expect(screen.getByText("Practice card")).toBeInTheDocument();
    expect(screen.queryByText("Foundation card")).not.toBeInTheDocument();
  });
});
