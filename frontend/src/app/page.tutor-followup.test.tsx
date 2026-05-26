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
        <button
          type="button"
          onClick={() => {
            const onStartNewRun = props.onStartNewRun as (() => void) | undefined;
            onStartNewRun?.();
          }}
        >
          start-new-run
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
    window.localStorage.clear();
  });

  it("rehydrates the last active run from localStorage on mount", async () => {
    window.localStorage.setItem("homepage:last-active-run-id", "run_123");
    getRunSnapshotMock.mockResolvedValue(
      buildRunSnapshot({
        run_id: "run_123",
        status: "streaming",
        current_stage: "stage_1_foundation",
      }),
    );
    getRunEventsMock.mockResolvedValue({
      run_id: "run_123",
      events: [],
    });

    render(<HomePage />);

    await waitFor(() => {
      expect(getRunSnapshotMock).toHaveBeenCalledWith("run_123");
    });
    expect(getRunEventsMock).toHaveBeenCalledWith("run_123");
    expect(connectRunStreamMock).toHaveBeenCalledWith(
      "run_123",
      expect.any(Function),
      expect.any(Function),
      expect.any(Function),
    );
  });

  it("preserves a completed last active run without reconnecting SSE", async () => {
    window.localStorage.setItem("homepage:last-active-run-id", "run_done_001");
    getRunSnapshotMock.mockResolvedValue(
      buildRunSnapshot({
        run_id: "run_done_001",
        status: "completed",
      }),
    );
    getRunEventsMock.mockResolvedValue({
      run_id: "run_done_001",
      events: [],
    });

    render(<HomePage />);

    await waitFor(() => {
      expect(getRunSnapshotMock).toHaveBeenCalledWith("run_done_001");
    });
    expect(getRunEventsMock).toHaveBeenCalledWith("run_done_001");
    expect(connectRunStreamMock).not.toHaveBeenCalled();
    expect(window.localStorage.getItem("homepage:last-active-run-id")).toBe("run_done_001");
  });

  it("preserves a failed last active run without reconnecting SSE", async () => {
    window.localStorage.setItem("homepage:last-active-run-id", "run_failed_001");
    getRunSnapshotMock.mockResolvedValue(
      buildRunSnapshot({
        run_id: "run_failed_001",
        status: "failed",
      }),
    );
    getRunEventsMock.mockResolvedValue({
      run_id: "run_failed_001",
      events: [],
    });

    render(<HomePage />);

    await waitFor(() => {
      expect(getRunSnapshotMock).toHaveBeenCalledWith("run_failed_001");
    });
    expect(connectRunStreamMock).not.toHaveBeenCalled();
    expect(window.localStorage.getItem("homepage:last-active-run-id")).toBe("run_failed_001");
  });

  it("clears a stale last active run id when snapshot recovery fails", async () => {
    window.localStorage.setItem("homepage:last-active-run-id", "missing_run");
    getRunSnapshotMock.mockRejectedValue(new Error("missing"));

    render(<HomePage />);

    await waitFor(() => {
      expect(getRunSnapshotMock).toHaveBeenCalledWith("missing_run");
    });
    await waitFor(() => {
      expect(window.localStorage.getItem("homepage:last-active-run-id")).toBeNull();
    });
    expect(connectRunStreamMock).not.toHaveBeenCalled();
  });

  it("clears the last active run id after successful cancellation", async () => {
    createRunMock.mockResolvedValue({
      run_id: "run_cancel_001",
      status: "pending",
      current_stage: "stage_1_foundation",
      stream_url: "/api/runs/run_cancel_001/stream",
      poll_url: "/api/runs/run_cancel_001",
      created_at: "2026-05-22T00:00:00Z",
    });
    getRunSnapshotMock
      .mockResolvedValueOnce(
        buildRunSnapshot({
          run_id: "run_cancel_001",
          status: "streaming",
        }),
      )
      .mockResolvedValueOnce(
        buildRunSnapshot({
          run_id: "run_cancel_001",
          status: "cancelled",
        }),
      );
    cancelRunMock.mockResolvedValue({
      run_id: "run_cancel_001",
      status: "cancelled",
      message: "已取消",
    });

    render(<HomePage />);

    fireEvent.click(screen.getByRole("button", { name: "submit" }));

    await waitFor(() => {
      expect(window.localStorage.getItem("homepage:last-active-run-id")).toBe("run_cancel_001");
    });

    fireEvent.click(screen.getByRole("button", { name: "取消任务" }));

    await waitFor(() => {
      expect(cancelRunMock).toHaveBeenCalledWith("run_cancel_001");
    });
    await waitFor(() => {
      expect(window.localStorage.getItem("homepage:last-active-run-id")).toBeNull();
    });
    await waitFor(() => {
      expect(latestSidebarProps?.mode).toBe("create");
    });
  });

  it("restores the homepage draft from localStorage", () => {
    window.localStorage.setItem("homepage:draft", "Need help with trees");

    render(<HomePage />);

    expect(screen.getByDisplayValue("Need help with trees")).toBeInTheDocument();
  });

  it("does not persist the default draft on first mount", () => {
    render(<HomePage />);

    expect(window.localStorage.getItem("homepage:draft")).toBeNull();
  });

  it("persists homepage draft changes to localStorage", () => {
    render(<HomePage />);

    fireEvent.change(screen.getByLabelText("draft"), {
      target: { value: "Need help with graphs" },
    });

    expect(window.localStorage.getItem("homepage:draft")).toBe("Need help with graphs");
  });

  it("persists the default draft after the user explicitly re-enters it", () => {
    render(<HomePage />);

    fireEvent.change(screen.getByLabelText("draft"), {
      target: { value: "Custom draft" },
    });
    fireEvent.change(screen.getByLabelText("draft"), {
      target: { value: "我在数据结构里的树和图部分比较薄弱，想在期末前拿到一套聚焦复习学习包。" },
    });

    expect(window.localStorage.getItem("homepage:draft")).toBe(
      "我在数据结构里的树和图部分比较薄弱，想在期末前拿到一套聚焦复习学习包。",
    );
  });

  it("clears the stored draft after a successful create-run submit", async () => {
    createRunMock.mockResolvedValue({
      run_id: "run_create_001",
      status: "pending",
      current_stage: "stage_1_foundation",
      stream_url: "/api/runs/run_create_001/stream",
      poll_url: "/api/runs/run_create_001",
      created_at: "2026-05-22T00:00:00Z",
    });
    getRunSnapshotMock.mockResolvedValue(
      buildRunSnapshot({
        run_id: "run_create_001",
        status: "streaming",
      }),
    );

    render(<HomePage />);

    fireEvent.change(screen.getByLabelText("draft"), {
      target: { value: "Need help with queues" },
    });
    fireEvent.click(screen.getByRole("button", { name: "submit" }));

    await waitFor(() => {
      expect(createRunMock).toHaveBeenCalled();
    });
    await waitFor(() => {
      expect(screen.getByLabelText("draft")).toHaveValue("");
    });
    expect(window.localStorage.getItem("homepage:draft")).toBeNull();
  });

  it("ignores duplicate create submits while a request is already in flight", async () => {
    let resolveCreate: ((value: unknown) => void) | null = null;
    createRunMock.mockImplementation(
      () =>
        new Promise((resolve) => {
          resolveCreate = resolve;
        }),
    );

    render(<HomePage />);

    fireEvent.change(screen.getByLabelText("draft"), {
      target: { value: "Need help with stacks" },
    });
    fireEvent.click(screen.getByRole("button", { name: "submit" }));
    fireEvent.click(screen.getByRole("button", { name: "submit" }));

    expect(createRunMock).toHaveBeenCalledTimes(1);

    resolveCreate?.({
      run_id: "run_create_once",
      status: "pending",
      current_stage: "stage_1_foundation",
      stream_url: "/api/runs/run_create_once/stream",
      poll_url: "/api/runs/run_create_once",
      created_at: "2026-05-22T00:00:00Z",
    });
    getRunSnapshotMock.mockResolvedValue(
      buildRunSnapshot({
        run_id: "run_create_once",
        status: "streaming",
      }),
    );

    await waitFor(() => {
      expect(connectRunStreamMock).toHaveBeenCalledWith(
        "run_create_once",
        expect.any(Function),
        expect.any(Function),
        expect.any(Function),
      );
    });
  });

  it("ignores stale recovery results after a new create submit begins", async () => {
    window.localStorage.setItem("homepage:last-active-run-id", "run_old_001");

    let resolveRecoverySnapshot: ((value: RunSnapshot) => void) | null = null;
    let resolveCreate: ((value: unknown) => void) | null = null;

    getRunSnapshotMock.mockImplementation(
      (runId: string) =>
        runId === "run_old_001"
          ? new Promise((resolve) => {
              resolveRecoverySnapshot = resolve;
            })
          : Promise.resolve(
              buildRunSnapshot({
                run_id: "run_new_001",
                status: "streaming",
              }),
            ),
    );
    getRunEventsMock.mockResolvedValue({
      run_id: "run_old_001",
      events: [],
    });
    createRunMock.mockImplementation(
      () =>
        new Promise((resolve) => {
          resolveCreate = resolve;
        }),
    );

    render(<HomePage />);

    fireEvent.change(screen.getByLabelText("draft"), {
      target: { value: "Need a fresh run" },
    });
    fireEvent.click(screen.getByRole("button", { name: "submit" }));

    resolveRecoverySnapshot?.(
      buildRunSnapshot({
        run_id: "run_old_001",
        status: "streaming",
      }),
    );
    resolveCreate?.({
      run_id: "run_new_001",
      status: "pending",
      current_stage: "stage_1_foundation",
      stream_url: "/api/runs/run_new_001/stream",
      poll_url: "/api/runs/run_new_001",
      created_at: "2026-05-22T00:00:00Z",
    });

    await waitFor(() => {
      expect(connectRunStreamMock).toHaveBeenCalledWith(
        "run_new_001",
        expect.any(Function),
        expect.any(Function),
        expect.any(Function),
      );
    });
    expect(connectRunStreamMock).not.toHaveBeenCalledWith(
      "run_old_001",
      expect.any(Function),
      expect.any(Function),
      expect.any(Function),
    );
    expect(latestSidebarProps?.mode).toBe("followup");
  });

  it("keeps recovery from reclaiming the page after a create request fails", async () => {
    window.localStorage.setItem("homepage:last-active-run-id", "run_old_failed_create");

    let resolveRecoverySnapshot: ((value: RunSnapshot) => void) | null = null;
    let resolveRecoveryEvents: ((value: { run_id: string; events: [] }) => void) | null = null;

    getRunSnapshotMock.mockImplementation(
      (runId: string) =>
        runId === "run_old_failed_create"
          ? new Promise((resolve) => {
              resolveRecoverySnapshot = resolve;
            })
          : Promise.reject(new Error("create failed")),
    );
    getRunEventsMock.mockImplementation(
      (runId: string) =>
        runId === "run_old_failed_create"
          ? new Promise((resolve) => {
              resolveRecoveryEvents = resolve;
            })
          : Promise.resolve({ run_id: runId, events: [] }),
    );
    createRunMock.mockRejectedValue(new Error("create failed"));

    render(<HomePage />);

    fireEvent.change(screen.getByLabelText("draft"), {
      target: { value: "Need a new run despite recovery" },
    });
    fireEvent.click(screen.getByRole("button", { name: "submit" }));

    await waitFor(() => {
      expect(createRunMock).toHaveBeenCalled();
    });

    resolveRecoverySnapshot?.(
      buildRunSnapshot({
        run_id: "run_old_failed_create",
        status: "streaming",
      }),
    );
    resolveRecoveryEvents?.({
      run_id: "run_old_failed_create",
      events: [],
    });

    await waitFor(() => {
      expect(connectRunStreamMock).not.toHaveBeenCalledWith(
        "run_old_failed_create",
        expect.any(Function),
        expect.any(Function),
        expect.any(Function),
      );
    });
    expect(latestSidebarProps?.mode).toBe("create");
  });

  it("ignores duplicate followup submits while a request is already in flight", async () => {
    window.localStorage.setItem("homepage:last-active-run-id", "run_followup_dupe");
    getRunSnapshotMock.mockResolvedValue(
      buildRunSnapshot({
        run_id: "run_followup_dupe",
        status: "streaming",
      }),
    );
    getRunEventsMock.mockResolvedValue({
      run_id: "run_followup_dupe",
      events: [],
    });

    let resolveFollowup: ((value: unknown) => void) | null = null;
    submitRunFollowupMock.mockImplementation(
      () =>
        new Promise((resolve) => {
          resolveFollowup = resolve;
        }),
    );

    render(<HomePage />);

    await waitFor(() => {
      expect(latestSidebarProps?.mode).toBe("followup");
    });

    fireEvent.change(screen.getByLabelText("draft"), {
      target: { value: "Need another explanation" },
    });
    fireEvent.click(screen.getByRole("button", { name: "submit" }));
    fireEvent.click(screen.getByRole("button", { name: "submit" }));

    expect(submitRunFollowupMock).toHaveBeenCalledTimes(1);

    resolveFollowup?.({
      run_id: "run_followup_dupe",
      status: "accepted",
      current_stage: "stage_1_foundation",
      accepted_at: "2026-05-22T00:00:10Z",
    });

    await waitFor(() => {
      expect(connectRunStreamMock).toHaveBeenCalledWith(
        "run_followup_dupe",
        expect.any(Function),
        expect.any(Function),
        expect.any(Function),
      );
    });
  });

  it("rolls back the optimistic student message when followup submission fails", async () => {
    window.localStorage.setItem("homepage:last-active-run-id", "run_followup_001");
    getRunSnapshotMock.mockResolvedValue(
      buildRunSnapshot({
        run_id: "run_followup_001",
        status: "streaming",
      }),
    );
    getRunEventsMock.mockResolvedValue({
      run_id: "run_followup_001",
      events: [],
    });
    submitRunFollowupMock.mockRejectedValue(new Error("followup failed"));

    render(<HomePage />);

    await waitFor(() => {
      expect(latestSidebarProps?.mode).toBe("followup");
    });

    fireEvent.change(screen.getByLabelText("draft"), {
      target: { value: "Why is BFS level-order?" },
    });
    fireEvent.click(screen.getByRole("button", { name: "submit" }));

    await waitFor(() => {
      expect(submitRunFollowupMock).toHaveBeenCalled();
    });
    await waitFor(() => {
      expect(screen.getByTestId("sidebar-messages")).not.toHaveTextContent("Why is BFS level-order?");
    });
  });

  it("allows switching a recovered run back to create mode", async () => {
    window.localStorage.setItem("homepage:last-active-run-id", "run_recover_001");
    getRunSnapshotMock.mockResolvedValue(
      buildRunSnapshot({
        run_id: "run_recover_001",
        status: "completed",
      }),
    );
    getRunEventsMock.mockResolvedValue({
      run_id: "run_recover_001",
      events: [],
    });

    render(<HomePage />);

    await waitFor(() => {
      expect(latestSidebarProps?.mode).toBe("followup");
    });

    fireEvent.click(screen.getByRole("button", { name: "start-new-run" }));

    await waitFor(() => {
      expect(latestSidebarProps?.mode).toBe("create");
    });
    expect(window.localStorage.getItem("homepage:last-active-run-id")).toBeNull();
  });

  it("clears the active run before creating a replacement run", async () => {
    window.localStorage.setItem("homepage:last-active-run-id", "run_old_002");
    getRunSnapshotMock.mockResolvedValue(
      buildRunSnapshot({
        run_id: "run_old_002",
        status: "completed",
      }),
    );
    getRunEventsMock.mockResolvedValue({
      run_id: "run_old_002",
      events: [],
    });
    createRunMock.mockResolvedValue({
      run_id: "run_new_002",
      status: "pending",
      current_stage: "stage_1_foundation",
      stream_url: "/api/runs/run_new_002/stream",
      poll_url: "/api/runs/run_new_002",
      created_at: "2026-05-22T00:00:00Z",
    });

    render(<HomePage />);

    await waitFor(() => {
      expect(latestSidebarProps?.mode).toBe("followup");
    });

    fireEvent.click(screen.getByRole("button", { name: "start-new-run" }));
    fireEvent.change(screen.getByLabelText("draft"), {
      target: { value: "Create a replacement run" },
    });

    getRunSnapshotMock.mockResolvedValue(
      buildRunSnapshot({
        run_id: "run_new_002",
        status: "streaming",
      }),
    );

    fireEvent.click(screen.getByRole("button", { name: "submit" }));

    await waitFor(() => {
      expect(createRunMock).toHaveBeenCalled();
    });
    await waitFor(() => {
      expect(window.localStorage.getItem("homepage:last-active-run-id")).toBe("run_new_002");
    });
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
