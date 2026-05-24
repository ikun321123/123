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
  LearningWorkspace: () => <div data-testid="learning-workspace">workspace</div>,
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
      input_summary: "Trees and graphs",
      latest_key_events: ["Learning package ready"],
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
                title: "Knowledge map",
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
            question: "Why does BFS feel level-order-like?",
            message: "Because both expand outward one layer at a time.",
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
        question: "Why does BFS feel level-order-like?",
        message: "Because both expand outward one layer at a time.",
        current_stage: "stage_1_foundation",
        triggered_cards: ["knowledge_map"],
      },
    });

    await waitFor(() => {
      expect(screen.getByTestId("sidebar-messages")).toHaveTextContent("Why does BFS feel level-order-like?");
    });
    expect(screen.getByTestId("sidebar-messages")).toHaveTextContent(
      "Because both expand outward one layer at a time.",
    );
    expect(getRunEventsMock).toHaveBeenCalledTimes(1);
  });

  it("presents the product innovation loop and demo navigation", () => {
    getRunSnapshotMock.mockResolvedValue(buildRunSnapshot());

    render(<HomePage />);

    const loop = screen.getByLabelText(/personalized learning loop/i);
    expect(loop).toHaveTextContent(/diagnose/i);
    expect(loop).toHaveTextContent(/plan/i);
    expect(loop).toHaveTextContent(/generate/i);
    expect(loop).toHaveTextContent(/feedback/i);
    expect(screen.getByRole("link", { name: /run history/i })).toHaveAttribute("href", "/runs");
  });

  it("optimistically appends tutor questions and avoids snapshot refresh for text-only tutor answers", async () => {
    createRunMock.mockResolvedValue({
      run_id: "run_tutor_001",
      status: "pending",
      current_stage: "stage_1_foundation",
      stream_url: "/api/runs/run_tutor_001/stream",
      poll_url: "/api/runs/run_tutor_001",
      created_at: "2026-05-22T00:00:00Z",
    });
    getRunSnapshotMock.mockResolvedValue(buildRunSnapshot());
    submitRunFollowupMock.mockResolvedValue({
      run_id: "run_tutor_001",
      status: "accepted",
      current_stage: "stage_1_foundation",
      accepted_at: "2026-05-22T00:06:00Z",
    });
    getRunEventsMock.mockResolvedValue({
      run_id: "run_tutor_001",
      events: [],
    });

    render(<HomePage />);

    fireEvent.click(screen.getByRole("button", { name: "submit" }));

    await waitFor(() => {
      expect(latestSidebarProps?.mode).toBe("followup");
    });

    fireEvent.change(screen.getByLabelText("draft"), {
      target: {
        value: "Why is BFS level-order-like?",
      },
    });
    fireEvent.click(screen.getByRole("button", { name: "submit" }));

    await waitFor(() => {
      expect(submitRunFollowupMock).toHaveBeenCalledWith("run_tutor_001", {
        message: "Why is BFS level-order-like?",
        mode: "tutor_question",
      });
    });
    await waitFor(() => {
      expect(screen.getByTestId("sidebar-messages")).toHaveTextContent("Why is BFS level-order-like?");
    });

    expect(getRunSnapshotMock).toHaveBeenCalledTimes(1);

    emitStreamMessage?.({
      event: "tutor_answer_ready",
      data: {
        question: "Why is BFS level-order-like?",
        message: "Because BFS expands one frontier at a time.",
        current_stage: "stage_1_foundation",
        triggered_cards: [],
      },
    });

    await waitFor(() => {
      expect(screen.getByTestId("sidebar-messages")).toHaveTextContent(
        "Because BFS expands one frontier at a time.",
      );
    });
    expect(getRunSnapshotMock).toHaveBeenCalledTimes(1);
  });

  it("refreshes the snapshot when tutor answers trigger card mutations", async () => {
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
                card_id: "card_practice_001",
                run_id: "run_tutor_001",
                stage_id: "stage_1_foundation",
                card_type: "practice_set",
                title: "Practice set",
                status: "ready",
                priority: "action",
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
    submitRunFollowupMock.mockResolvedValue({
      run_id: "run_tutor_001",
      status: "accepted",
      current_stage: "stage_1_foundation",
      accepted_at: "2026-05-22T00:06:00Z",
    });
    getRunEventsMock
      .mockResolvedValueOnce({
        run_id: "run_tutor_001",
        events: [],
      })
      .mockResolvedValueOnce({
        run_id: "run_tutor_001",
        events: [
          {
            event_id: "evt_tutor_002",
            event_type: "tutor_answer_ready",
            stage: "tutor_stage",
            payload: {
              question: "Give me short exercises.",
              message: "I added a short practice set for you.",
              current_stage: "stage_1_foundation",
              triggered_cards: ["practice_set"],
            },
            created_at: "2026-05-22T00:07:00Z",
          },
        ],
      });

    render(<HomePage />);

    fireEvent.click(screen.getByRole("button", { name: "submit" }));

    await waitFor(() => {
      expect(latestSidebarProps?.mode).toBe("followup");
    });

    fireEvent.change(screen.getByLabelText("draft"), {
      target: {
        value: "Give me short exercises.",
      },
    });
    fireEvent.click(screen.getByRole("button", { name: "submit" }));

    await waitFor(() => {
      expect(submitRunFollowupMock).toHaveBeenCalledWith("run_tutor_001", {
        message: "Give me short exercises.",
        mode: "tutor_question",
      });
    });

    emitStreamMessage?.({
      event: "tutor_answer_ready",
      data: {
        question: "Give me short exercises.",
        message: "I added a short practice set for you.",
        current_stage: "stage_1_foundation",
        triggered_cards: ["practice_set"],
      },
    });

    await waitFor(() => {
      expect(getRunSnapshotMock).toHaveBeenCalledTimes(2);
    });
    await waitFor(() => {
      expect(screen.getByTestId("sidebar-messages")).toHaveTextContent("I added a short practice set for you.");
    });
  });

  it("keeps main snapshot refreshes independent from run events", async () => {
    createRunMock.mockResolvedValue({
      run_id: "run_tutor_001",
      status: "pending",
      current_stage: "stage_1_foundation",
      stream_url: "/api/runs/run_tutor_001/stream",
      poll_url: "/api/runs/run_tutor_001",
      created_at: "2026-05-22T00:00:00Z",
    });
    getRunSnapshotMock.mockResolvedValue(buildRunSnapshot());
    getRunEventsMock.mockResolvedValue({
      run_id: "run_tutor_001",
      events: [],
    });

    render(<HomePage />);

    fireEvent.click(screen.getByRole("button", { name: "submit" }));

    await waitFor(() => {
      expect(getRunSnapshotMock).toHaveBeenCalledTimes(1);
    });
    expect(getRunEventsMock).not.toHaveBeenCalled();

    emitStreamMessage?.({
      event: "card_ready",
      data: {
        stage_id: "stage_1_foundation",
      },
    });

    await waitFor(() => {
      expect(getRunSnapshotMock).toHaveBeenCalledTimes(2);
    });
    expect(getRunEventsMock).not.toHaveBeenCalled();
  });
});
