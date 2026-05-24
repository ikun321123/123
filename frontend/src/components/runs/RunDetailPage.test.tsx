import "@testing-library/jest-dom/vitest";
import { render, screen } from "@testing-library/react";
import type { ReactNode } from "react";
import { describe, expect, it, vi } from "vitest";

vi.mock("next/link", () => ({
  default: ({ children, href }: { children: ReactNode; href: string }) => <a href={href}>{children}</a>,
}));

import { RunDetailPage } from "@/src/components/runs/RunDetailPage";
import type { RunEventRecord, RunSnapshot, RunTaskRecord } from "@/src/lib/types";

describe("RunDetailPage", () => {
  it("renders summary, events, and tasks", () => {
    render(
      <RunDetailPage
        run={
          {
            run_id: "run_123",
            status: "completed",
            current_stage: "stage_3_output",
            created_at: "2026-05-23T10:00:00Z",
            updated_at: "2026-05-23T10:10:00Z",
          } as RunSnapshot
        }
        events={[
          {
            event_id: "evt_1",
            event_type: "run_completed",
            payload: { message: "Finished" },
            created_at: "2026-05-23T10:10:00Z",
          } satisfies RunEventRecord,
        ]}
        tasks={[
          {
            task_id: "task_1",
            run_id: "run_123",
            task_type: "planning_task",
            stage_id: "stage_2_cards",
            status: "succeeded",
          } satisfies RunTaskRecord,
        ]}
      />,
    );

    expect(screen.getByText("run_123")).toBeInTheDocument();
    expect(screen.getByText(/status:\s*completed/i)).toBeInTheDocument();
    expect(screen.getByText(/current stage:\s*stage_3_output/i)).toBeInTheDocument();
    expect(screen.getByText("run_completed")).toBeInTheDocument();
    expect(screen.getByText(/planning_task/i)).toBeInTheDocument();
    expect(screen.getByRole("heading", { name: /evidence center/i })).toBeInTheDocument();
    expect(screen.getByText(/observable orchestration trail/i)).toBeInTheDocument();
  });

  it("does not present a live cancel action for terminal runs", () => {
    render(
      <RunDetailPage
        run={
          {
            run_id: "run_terminal_001",
            status: "completed",
            current_stage: "stage_3_output",
            created_at: "2026-05-23T10:00:00Z",
            updated_at: "2026-05-23T10:10:00Z",
          } as RunSnapshot
        }
        events={[]}
        tasks={[]}
      />,
    );

    expect(screen.queryByRole("button", { name: /cancel run/i })).not.toBeInTheDocument();
  });

  it("renders empty states for events and tasks", () => {
    render(
      <RunDetailPage
        run={
          {
            run_id: "run_empty_001",
            status: "streaming",
            current_stage: "stage_2_cards",
            created_at: "2026-05-23T10:00:00Z",
            updated_at: "2026-05-23T10:10:00Z",
          } as RunSnapshot
        }
        events={[]}
        tasks={[]}
      />,
    );

    expect(screen.getByText(/no events recorded yet/i)).toBeInTheDocument();
    expect(screen.getByText(/no tasks recorded yet/i)).toBeInTheDocument();
  });

  it("renders footer links back to the workspace and learner profile", () => {
    render(
      <RunDetailPage
        run={
          {
            run_id: "run_links_001",
            status: "streaming",
            current_stage: "stage_2_cards",
            created_at: "2026-05-23T10:00:00Z",
            updated_at: "2026-05-23T10:10:00Z",
          } as RunSnapshot
        }
        events={[]}
        tasks={[]}
      />,
    );

    expect(screen.getByRole("link", { name: /back to workspace/i })).toHaveAttribute("href", "/");
    expect(screen.getByRole("link", { name: /view learner profile/i })).toHaveAttribute(
      "href",
      "/runs/run_links_001/profile",
    );
  });
});
