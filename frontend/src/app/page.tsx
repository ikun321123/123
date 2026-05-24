"use client";

import { useEffect, useRef, useState } from "react";
import type { ComponentProps, ComponentType } from "react";
import Link from "next/link";

import { PageShell } from "@/src/components/layout/PageShell";
import { CopilotSidebar } from "@/src/components/sidebar/CopilotSidebar";
import { LearningWorkspace } from "@/src/components/workspace/LearningWorkspace";
import styles from "./page.module.css";
import {
  cancelRun,
  createRun,
  getRunEvents,
  getRunSnapshot,
  regenerateCard,
  submitRunFollowup,
} from "@/src/lib/api";
import { connectRunStream } from "@/src/lib/sse";
import type {
  CardActionRequest,
  CreateRunPayload,
  ResourceCard,
  RunEventRecord,
  RunSnapshot,
  RunStatus,
  SidebarMessage,
  SseMessage,
  TutorAnswerEventData,
} from "@/src/lib/types";

type ComposerMode = "create" | "followup";

const DEFAULT_CREATE_PAYLOAD: Omit<CreateRunPayload, "user_input"> = {
  goal_type: "final-exam",
  time_budget: "7_days",
  preferred_resource_style: ["explanation", "quiz", "code-demo"],
  course_scope: ["tree", "graph", "sorting"],
  student_id: "student_demo_001",
};

function buildIdempotencyKey() {
  return `frontend-${Date.now()}`;
}

function isTerminalRunStatus(status: RunStatus | string | undefined): boolean {
  return status === "completed" || status === "partial_completed" || status === "failed" || status === "cancelled";
}

function isTutorAnswerEventData(data: Record<string, unknown>): data is TutorAnswerEventData {
  return typeof data.message === "string" && typeof data.question === "string";
}

function buildSidebarMessagesFromEvents(events: RunEventRecord[]): SidebarMessage[] {
  const messages: SidebarMessage[] = [];

  for (const event of events) {
    if (event.event_type !== "tutor_answer_ready" || !isTutorAnswerEventData(event.payload)) {
      continue;
    }

    messages.push({
      id: `${event.event_id}:question`,
      role: "student",
      text: event.payload.question,
      createdAt: event.created_at ?? undefined,
    });
    messages.push({
      id: `${event.event_id}:answer`,
      role: "tutor",
      text: event.payload.message,
      createdAt: event.created_at ?? undefined,
      triggeredCards: event.payload.triggered_cards,
    });
  }

  return messages;
}

function mergeSidebarMessages(
  eventMessages: SidebarMessage[],
  currentMessages: SidebarMessage[],
): SidebarMessage[] {
  const eventMessageKeys = new Set(
    eventMessages.map((message) => `${message.role}:${message.text}`),
  );
  const pendingMessages = currentMessages.filter(
    (message) => !eventMessageKeys.has(`${message.role}:${message.text}`),
  );

  return [...eventMessages, ...pendingMessages];
}

type CopilotSidebarWithMessagesProps = ComponentProps<typeof CopilotSidebar> & {
  messages: SidebarMessage[];
};

const CopilotSidebarWithMessages = CopilotSidebar as ComponentType<CopilotSidebarWithMessagesProps>;

export default function HomePage() {
  const [draft, setDraft] = useState(
    "I struggle with trees and graphs in data structures, and I want a focused prep plan before finals.",
  );
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [isCancelling, setIsCancelling] = useState(false);
  const [run, setRun] = useState<RunSnapshot | null>(null);
  const [streamState, setStreamState] = useState("Not connected");
  const [errorMessage, setErrorMessage] = useState("");
  const [lastSubmittedPrompt, setLastSubmittedPrompt] = useState("");
  const [sidebarMessages, setSidebarMessages] = useState<SidebarMessage[]>([]);
  const eventSourceRef = useRef<EventSource | null>(null);
  const cancelledRunIdRef = useRef<string | null>(null);

  const composerMode: ComposerMode = run ? "followup" : "create";

  useEffect(() => {
    return () => {
      eventSourceRef.current?.close();
    };
  }, []);

  async function refreshRunSnapshot(runId: string) {
    const nextSnapshot = await getRunSnapshot(runId);
    setRun(nextSnapshot);
    return nextSnapshot;
  }

  async function hydrateTutorMessages(runId: string) {
    const runEvents = await getRunEvents(runId);
    setSidebarMessages((current) =>
      mergeSidebarMessages(buildSidebarMessagesFromEvents(runEvents.events), current),
    );
  }

  function closeRunStream() {
    eventSourceRef.current?.close();
    eventSourceRef.current = null;
  }

  function connectToRun(runId: string) {
    closeRunStream();
    eventSourceRef.current = connectRunStream(
      runId,
      (message) => {
        void handleStreamMessage(runId, message).catch((error: unknown) => {
          const nextMessage = error instanceof Error ? error.message : "Failed to process run updates.";
          setErrorMessage(nextMessage);
        });
      },
      () => setStreamState("SSE connected"),
      () => {
        if (cancelledRunIdRef.current === runId) {
          setStreamState("SSE closed");
          return;
        }
        setStreamState("SSE error");
      },
    );
  }

  async function handleStreamMessage(runId: string, message: SseMessage) {
    setStreamState(`Received: ${message.event}`);

    if (message.event === "run_cancelled") {
      cancelledRunIdRef.current = runId;
      setIsCancelling(false);
      closeRunStream();
      const nextSnapshot = await refreshRunSnapshot(runId);
      setStreamState(`Cancelled: ${nextSnapshot.status}`);
      return;
    }

    if (message.event === "tutor_answer_ready" && isTutorAnswerEventData(message.data)) {
      const tutorAnswer = message.data;

      setSidebarMessages((current) => [
        ...current,
        {
          id: `tutor-answer-${Date.now()}`,
          role: "tutor",
          text: tutorAnswer.message,
          triggeredCards: tutorAnswer.triggered_cards,
        },
      ]);

      if (tutorAnswer.triggered_cards.length > 0) {
        await refreshRunSnapshot(runId);
        await hydrateTutorMessages(runId);
      }

      return;
    }

    if (
      message.event === "run_status" ||
      message.event === "profile_ready" ||
      message.event === "profile_updated" ||
      message.event === "snapshot_frozen" ||
      message.event === "path_ready" ||
      message.event === "card_ready" ||
      message.event === "card_failed" ||
      message.event === "card_regeneration_started" ||
      message.event === "run_failed" ||
      message.event === "run_completed"
    ) {
      const nextSnapshot = await refreshRunSnapshot(runId);

      if (nextSnapshot.status === "cancelling") {
        setIsCancelling(true);
      } else {
        setIsCancelling(false);
      }

      if (isTerminalRunStatus(nextSnapshot.status) && nextSnapshot.status !== "cancelled") {
        closeRunStream();
        setStreamState(`Closed: ${nextSnapshot.status}`);
      }
    }
  }

  async function handleCreateRun() {
    const nextPrompt = draft.trim();
    if (!nextPrompt) {
      return;
    }

    setIsSubmitting(true);
    setIsCancelling(false);
    setErrorMessage("");
    cancelledRunIdRef.current = null;
    closeRunStream();

    try {
      const createResponse = await createRun(
        {
          ...DEFAULT_CREATE_PAYLOAD,
          user_input: nextPrompt,
        },
        buildIdempotencyKey(),
      );

      await refreshRunSnapshot(createResponse.run_id);
      setLastSubmittedPrompt(nextPrompt);
      setDraft("");
      setStreamState(`Created: ${createResponse.status}`);
      connectToRun(createResponse.run_id);
    } catch (error) {
      const nextMessage = error instanceof Error ? error.message : "Failed to create learning run.";
      setErrorMessage(nextMessage);
    } finally {
      setIsSubmitting(false);
    }
  }

  async function handleFollowupSubmit() {
    const nextPrompt = draft.trim();
    if (!run || !nextPrompt) {
      return;
    }

    setIsSubmitting(true);
    setErrorMessage("");
    try {
      setSidebarMessages((current) => [
        ...current,
        {
          id: `student-question-${Date.now()}`,
          role: "student",
          text: nextPrompt,
        },
      ]);

      const response = await submitRunFollowup(run.run_id, {
        message: nextPrompt,
        mode: "tutor_question",
      });
      setLastSubmittedPrompt(nextPrompt);
      setDraft("");
      setStreamState(`Followup accepted: ${response.status}`);
      connectToRun(run.run_id);
    } catch (error) {
      const nextMessage = error instanceof Error ? error.message : "Failed to send followup.";
      setErrorMessage(nextMessage);
    } finally {
      setIsSubmitting(false);
    }
  }

  async function handleSubmit() {
    if (composerMode === "create") {
      await handleCreateRun();
      return;
    }

    await handleFollowupSubmit();
  }

  async function handleCancelRun() {
    if (!run?.run_id || isCancelling || !run.status || isTerminalRunStatus(run.status)) {
      return;
    }

    setErrorMessage("");
    setIsCancelling(true);
    setRun((current) => {
      if (current?.run_id !== run.run_id) {
        return current;
      }

      return {
        ...current,
        status: "cancelling",
        cancel_state: "cancelling",
      };
    });
    setStreamState("Cancelling...");

    try {
      const response = await cancelRun(run.run_id);
      setStreamState(response.message ?? `Cancelling: ${response.status}`);
      const nextSnapshot = await refreshRunSnapshot(run.run_id);

      if (nextSnapshot.status === "cancelled") {
        cancelledRunIdRef.current = run.run_id;
        setIsCancelling(false);
        closeRunStream();
        setStreamState("Cancelled");
      }
    } catch (error) {
      const nextMessage = error instanceof Error ? error.message : "Failed to cancel run.";
      setErrorMessage(nextMessage);
      setIsCancelling(false);
      await refreshRunSnapshot(run.run_id);
    }
  }

  async function handleCardAction(request: CardActionRequest) {
    if (request.action.kind !== "regenerate_card") {
      throw new Error(`Unsupported action kind: ${request.action.kind}`);
    }

    const response = await regenerateCard(request.runId, {
      card_id: request.cardId,
      stage_id: request.stageId,
    });

    if (response.status !== "accepted") {
      throw new Error(response.message || "Card refresh was not accepted.");
    }

    await refreshRunSnapshot(request.runId);
  }

  const currentStageId = run?.current_stage;
  const currentStageCards: ResourceCard[] = currentStageId ? (run?.cards_by_stage?.[currentStageId] ?? []) : [];
  const canCancel =
    Boolean(run?.run_id) &&
    !isSubmitting &&
    !isCancelling &&
    !isTerminalRunStatus(run?.status);
  const inputSummary = run?.sidebar_summary?.input_summary ?? lastSubmittedPrompt;
  const events = run?.sidebar_summary?.latest_key_events ?? [];
  const generatedCardCount = Object.values(run?.cards_by_stage ?? {}).reduce(
    (total, cards) => total + cards.length,
    0,
  );
  const stageCount = run?.learning_path?.stages?.length ?? 0;
  const knowledgeUnitCount = run?.retrieval_snapshot_summary?.unit_count ?? 0;
  const riskLevel = run?.assessment_summary?.learning_risk_level ?? "profiling";

  return (
    <div className={styles.page}>
      <header className={styles.topBar}>
        <div className={styles.brandLockup}>
          <span className={styles.brandMark}>DS</span>
          <div>
            <p className={styles.brandName}>Adaptive Data Structure Studio</p>
            <p className={styles.brandMeta}>RAG + multi-agent personalized learning prototype</p>
          </div>
        </div>
        <nav aria-label="Demo navigation" className={styles.navActions}>
          <Link className={styles.navLink} href="/runs">Run history</Link>
          {run?.run_id ? <Link className={styles.navLink} href={`/runs/${run.run_id}`}>View run details</Link> : null}
          {run?.run_id ? (
            <Link className={styles.navLink} href={`/runs/${run.run_id}/profile`}>
              View learner profile
            </Link>
          ) : null}
          <button className={styles.cancelButton} disabled={!canCancel} onClick={handleCancelRun} type="button">
            {isCancelling || run?.status === "cancelling" ? "Cancelling..." : "Cancel run"}
          </button>
        </nav>
      </header>

      <section className={styles.showcase} aria-labelledby="innovation-heading">
        <div className={styles.heroCopy}>
          <p className={styles.eyebrow}>Product innovation focus</p>
          <h1 className={styles.headline} id="innovation-heading">
            A learning system that improves as the student responds.
          </h1>
          <p className={styles.lead}>
            Built for data structure learning, this prototype turns RAG retrieval and
            multi-agent orchestration into a closed loop: diagnose the learner, plan the
            path, generate resources, capture feedback, and re-plan with a richer profile.
          </p>
          <div className={styles.loopRail} aria-label="Personalized learning loop">
            {["Diagnose", "Plan", "Generate", "Practice", "Feedback", "Re-plan"].map((step) => (
              <span className={styles.loopStep} key={step}>{step}</span>
            ))}
          </div>
        </div>
        <aside className={styles.proofPanel} aria-label="Live product evidence">
          <p className={styles.eyebrow}>Live proof board</p>
          <h2 className={styles.proofTitle}>Personalized loop telemetry</h2>
          <p className={styles.proofText}>
            The workspace below is the real demo surface: every run exposes profile,
            path, retrieval, card generation, tutor followup, and assessment signals.
          </p>
          <div className={styles.metricGrid}>
            <div className={styles.metric}>
              <span className={styles.metricValue}>{run?.status ?? "idle"}</span>
              <span className={styles.metricLabel}>Run state</span>
            </div>
            <div className={styles.metric}>
              <span className={styles.metricValue}>{stageCount}</span>
              <span className={styles.metricLabel}>Planned stages</span>
            </div>
            <div className={styles.metric}>
              <span className={styles.metricValue}>{generatedCardCount}</span>
              <span className={styles.metricLabel}>Generated cards</span>
            </div>
            <div className={styles.metric}>
              <span className={styles.metricValue}>{knowledgeUnitCount}</span>
              <span className={styles.metricLabel}>Knowledge units</span>
            </div>
            <div className={styles.metric}>
              <span className={styles.metricValue}>{riskLevel}</span>
              <span className={styles.metricLabel}>Learning risk</span>
            </div>
            <div className={styles.metric}>
              <span className={styles.metricValue}>{streamState}</span>
              <span className={styles.metricLabel}>SSE channel</span>
            </div>
          </div>
        </aside>
      </section>

      <PageShell
        sidebar={
          <CopilotSidebarWithMessages
            mode={composerMode}
            runId={run?.run_id ?? null}
            learnerProfile={run?.learner_profile ?? null}
            inputSummary={inputSummary}
            events={events}
            messages={sidebarMessages}
            draft={draft}
            isSubmitting={isSubmitting}
            errorMessage={errorMessage}
            streamState={streamState}
            onDraftChange={setDraft}
            onSubmit={handleSubmit}
          />
        }
        workspace={
          <LearningWorkspace
            run={run}
            currentStageCards={currentStageCards}
            streamState={streamState}
            onCardAction={handleCardAction}
          />
        }
      />
    </div>
  );
}
