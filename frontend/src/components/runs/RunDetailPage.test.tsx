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
            payload: { message: "任务完成" },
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
    expect(screen.getByText("状态：已完成")).toBeInTheDocument();
    expect(screen.getByText(/阶段：stage_3_output/i)).toBeInTheDocument();
    expect(screen.getByText("run_completed")).toBeInTheDocument();
    expect(screen.getByText(/planning_task/i)).toBeInTheDocument();
    expect(screen.getByRole("heading", { name: /运行证据中心/i })).toBeInTheDocument();
    expect(screen.getByText(/画像、检索快照、规划任务/i)).toBeInTheDocument();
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

    expect(screen.queryByRole("button", { name: /取消任务/i })).not.toBeInTheDocument();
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

    expect(screen.getByText(/暂无事件记录/i)).toBeInTheDocument();
    expect(screen.getByText(/暂无编排任务记录/i)).toBeInTheDocument();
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

    expect(screen.getByRole("link", { name: /返回学习工作台/i })).toHaveAttribute("href", "/");
    expect(screen.getByRole("link", { name: /查看学习者画像/i })).toHaveAttribute(
      "href",
      "/runs/run_links_001/profile",
    );
  });
  it("renders a graceful fallback when run detail data is unavailable", () => {
    render(
      <RunDetailPage
        run={null}
        runId="run_missing_001"
        events={[]}
        tasks={[]}
        errorMessage="Get run snapshot failed: 503"
      />,
    );

    expect(screen.getByRole("heading", { name: "任务详情暂时不可用" })).toBeInTheDocument();
    expect(screen.getByText("run_missing_001")).toBeInTheDocument();
    expect(screen.getByText(/Get run snapshot failed: 503/i)).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "返回学习工作台" })).toHaveAttribute("href", "/");
    expect(screen.getByRole("link", { name: "查看运行历史" })).toHaveAttribute("href", "/runs");
  });
});
