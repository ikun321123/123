import "@testing-library/jest-dom/vitest";
import type { ReactNode } from "react";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import HomePage from "@/src/app/page";
import type { RunSnapshot, SseMessage } from "@/src/lib/types";

const createRunMock = vi.fn();
const getRunSnapshotMock = vi.fn();
const getRunEventsMock = vi.fn();
const submitRunFollowupMock = vi.fn();
const cancelRunMock = vi.fn();
const regenerateCardMock = vi.fn();
const connectRunStreamMock = vi.fn();
const closeStreamMock = vi.fn();

let latestSidebarProps: Record<string, unknown> | null = null;
let emitStreamMessage: ((message: SseMessage) => void) | null = null;

vi.mock("next/link", () => ({
  default: ({ children, href }: { children: ReactNode; href: string }) => <a href={href}>{children}</a>,
}));

vi.mock("@/src/components/layout/PageShell", () => ({
  PageShell: ({ sidebar, workspace }: { sidebar: ReactNode; workspace: ReactNode }) => (
    <div>
      <div data-testid="sidebar-slot">{sidebar}</div>
      <div data-testid="workspace-slot">{workspace}</div>
    </div>
  ),
}));

vi.mock("@/src/components/workspace/LearningWorkspace", () => ({
  LearningWorkspace: () => <div data-testid="learning-workspace">学习工作台</div>,
}));

vi.mock("@/src/components/sidebar/CopilotSidebar", () => ({
  CopilotSidebar: (props: Record<string, unknown>) => {
    latestSidebarProps = props;

    return (
      <div>
        <div data-testid="sidebar-messages">{JSON.stringify(props.messages ?? [])}</div>
        <div data-testid="sidebar-events">{JSON.stringify(props.events ?? [])}</div>
        <div data-testid="sidebar-stream-state">{String(props.streamState ?? "")}</div>
        <textarea
          aria-label="draft"
          value={String(props.draft ?? "")}
          onChange={(event) => {
            const onDraftChange = props.onDraftChange as ((value: string) => void) | undefined;
            onDraftChange?.(event.currentTarget.value);
          }}
        />
        <button
          type="button"
          onClick={() => {
            const onSubmit = props.onSubmit as (() => void) | undefined;
            onSubmit?.();
          }}
        >
          submit
        </button>
      </div>
    );
  },
}));

vi.mock("@/src/lib/api", () => ({
  createRun: (...args: unknown[]) => createRunMock(...args),
  getRunSnapshot: (...args: unknown[]) => getRunSnapshotMock(...args),
  getRunEvents: (...args: unknown[]) => getRunEventsMock(...args),
  submitRunFollowup: (...args: unknown[]) => submitRunFollowupMock(...args),
  cancelRun: (...args: unknown[]) => cancelRunMock(...args),
  regenerateCard: (...args: unknown[]) => regenerateCardMock(...args),
}));

vi.mock("@/src/lib/sse", () => ({
  connectRunStream: (...args: unknown[]) => connectRunStreamMock(...args),
}));

function buildRunSnapshot(overrides: Partial<RunSnapshot> = {}): RunSnapshot {
  return {
    run_id: "run_tutor_001",
    status: "completed",
    current_stage: "stage_1_foundation",
    created_at: "2026-05-22T00:00:00Z",
    updated_at: "2026-05-22T00:05:00Z",
    cards_by_stage: {
      stage_1_foundation: [],
    },
    sidebar_summary: {
      input_summary: "树和图",
      latest_key_events: ["学习包已就绪"],
      failure: null,
    },
    ...overrides,
  };
}

describe("HomePage tutor followup state", () => {
  beforeEach(() => {
    latestSidebarProps = null;
    emitStreamMessage = null;
    createRunMock.mockReset();
    getRunSnapshotMock.mockReset();
    getRunEventsMock.mockReset();
    submitRunFollowupMock.mockReset();
    cancelRunMock.mockReset();
    regenerateCardMock.mockReset();
    connectRunStreamMock.mockReset();
    closeStreamMock.mockReset();

    connectRunStreamMock.mockImplementation(
      (_runId: string, onMessage: (message: SseMessage) => void, onOpen?: () => void) => {
        emitStreamMessage = onMessage;
        onOpen?.();
        return {
          close: closeStreamMock,
        } as unknown as EventSource;
      },
    );
  });

  it("hydrates sidebar messages from run events during tutor card refresh", async () => {
    createRunMock.mockResolvedValue({
      run_id: "run_tutor_001",
      status: "pending",
      current_stage: "stage_1_foundation",
      stream_url: "/api/runs/run_tutor_001/stream",
      poll_url: "/api/runs/run_tutor_001",
      created_at: "2026-05-22T00:00:00Z",
    });
    getRunSnapshotMock
      .mockResolvedValueOnce(buildRunSnapshot())
      .mockResolvedValueOnce(
        buildRunSnapshot({
          cards_by_stage: {
            stage_1_foundation: [
              {
                card_id: "card_knowledge_001",
                run_id: "run_tutor_001",
                stage_id: "stage_1_foundation",
                card_type: "knowledge_map",
                title: "知识图谱",
                status: "ready",
                priority: "secondary",
                default_expanded: false,
                retryable: true,
                error: null,
                summary_tags: [],
                citations: [],
                source_snapshot_ids: [],
                actions: [],
                body: {},
              },
            ],
          },
        }),
      );
    getRunEventsMock.mockResolvedValue({
      run_id: "run_tutor_001",
      events: [
        {
          event_id: "evt_tutor_001",
          event_type: "tutor_answer_ready",
          stage: "tutor_stage",
          payload: {
            question: "为什么 BFS 会给人层序遍历的感觉？",
            message: "因为它们都会一层一层向外扩展。",
            current_stage: "stage_1_foundation",
            triggered_cards: ["knowledge_map"],
          },
          created_at: "2026-05-22T00:01:00Z",
        },
      ],
    });

    render(<HomePage />);

    fireEvent.click(screen.getByRole("button", { name: "submit" }));

    await waitFor(() => {
      expect(latestSidebarProps?.mode).toBe("followup");
    });

    emitStreamMessage?.({
      event: "tutor_answer_ready",
      data: {
        question: "为什么 BFS 会给人层序遍历的感觉？",
        message: "因为它们都会一层一层向外扩展。",
        current_stage: "stage_1_foundation",
        triggered_cards: ["knowledge_map"],
      },
    });

    await waitFor(() => {
      expect(screen.getByTestId("sidebar-messages")).toHaveTextContent("为什么 BFS 会给人层序遍历的感觉？");
    });
    expect(screen.getByTestId("sidebar-messages")).toHaveTextContent("因为它们都会一层一层向外扩展。");
    expect(getRunEventsMock).toHaveBeenCalledTimes(1);
  });

  it("presents the product innovation loop and demo navigation", () => {
    getRunSnapshotMock.mockResolvedValue(buildRunSnapshot());

    render(<HomePage />);

    const loop = screen.getByLabelText(/个性化学习闭环/i);
    expect(loop).toHaveTextContent(/诊断/i);
    expect(loop).toHaveTextContent(/规划/i);
    expect(loop).toHaveTextContent(/生成/i);
    expect(loop).toHaveTextContent(/反馈/i);
    expect(screen.getByRole("link", { name: /任务历史/i })).toHaveAttribute("href", "/runs");
  });
});
