import "@testing-library/jest-dom/vitest";
import { fireEvent, render, screen, within } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { LearningWorkspace } from "./LearningWorkspace";
import type { ResourceCard, RunSnapshot } from "@/src/lib/types";

function buildCard(overrides: Partial<ResourceCard>): ResourceCard {
  return {
    card_id: "card_1",
    run_id: "run_workspace_001",
    stage_id: "stage_1_foundation",
    card_type: "concept_explainer",
    slot_key: "concept_explainer:stage_1_foundation",
    title: "Foundation card",
    subtitle: "Clarify the foundation.",
    status: "ready",
    priority: "primary",
    default_expanded: true,
    retryable: true,
    error: null,
    summary_tags: ["BFS"],
    citations: [],
    source_snapshot_ids: [],
    actions: [],
    body: {
      diagnosis: {
        weak_point_summary: "Traversal order is unclear.",
        why_this_happens: "The learner mixes queue and stack behavior.",
      },
    },
    ...overrides,
  };
}

function buildRun(): RunSnapshot {
  const foundationCard = buildCard({});
  const practiceCard = buildCard({
    card_id: "card_2",
    stage_id: "stage_2_practice",
    card_type: "practice_set",
    slot_key: "practice_set:stage_2_practice",
    title: "Practice card",
    status: "streaming",
    body: {
      questions: [
        {
          question_id: "q_1",
          prompt: "Which search uses a queue?",
          hint: "Think layer by layer.",
        },
      ],
    },
  });

  return {
    run_id: "run_workspace_001",
    status: "streaming",
    current_stage: "stage_1_foundation",
    created_at: "2026-05-25T00:00:00Z",
    updated_at: "2026-05-25T00:01:00Z",
    learning_path: {
      path_title: "Traversal sprint",
      estimated_total_time: "20 minutes",
      current_stage_index: 1,
      stages: [
        {
          stage_id: "stage_1_foundation",
          label: "Foundation",
          status: "current",
          goal: "Clarify core ideas.",
        },
        {
          stage_id: "stage_2_practice",
          label: "Practice",
          status: "upcoming",
          goal: "Validate with exercises.",
        },
      ],
    },
    cards_by_stage: {
      stage_1_foundation: [foundationCard],
      stage_2_practice: [practiceCard],
    },
    stage_slots: {
      stage_1_foundation: {
        concept_explainer: "concept_explainer:stage_1_foundation",
      },
      stage_2_practice: {
        practice_set: "practice_set:stage_2_practice",
      },
    },
    sidebar_summary: {
      input_summary: "I need help with trees and graphs.",
      latest_key_events: [],
    },
  };
}

describe("LearningWorkspace", () => {
  it("switches visible cards when a stage tab is selected", () => {
    const run = buildRun();

    render(
      <LearningWorkspace
        run={run}
        currentStageCards={run.cards_by_stage?.stage_1_foundation ?? []}
        streamState="SSE connected"
      />,
    );

    expect(screen.getByText("Foundation card")).toBeInTheDocument();
    fireEvent.click(screen.getByRole("tab", { name: /Practice/ }));
    expect(screen.getByText("Practice card")).toBeInTheDocument();
    expect(screen.queryByText("Foundation card")).not.toBeInTheDocument();
    expect(screen.getByText("待开始 · 0/1 已完成")).toBeInTheDocument();
  });

  it("shows stage and card progress", () => {
    const run = buildRun();

    render(
      <LearningWorkspace
        run={run}
        currentStageCards={run.cards_by_stage?.stage_1_foundation ?? []}
        streamState="SSE connected"
      />,
    );

    const progress = screen.getByLabelText("学习进度");
    expect(within(progress).getByText("阶段进度")).toBeInTheDocument();
    expect(within(progress).getByText("卡片完成度")).toBeInTheDocument();
    expect(within(progress).getByText("1/2")).toBeInTheDocument();
    expect(screen.getByText("进行中")).toBeInTheDocument();
  });
});
