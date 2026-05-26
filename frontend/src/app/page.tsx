"use client";

import { useEffect, useRef, useState } from "react";
import type { ComponentProps, ComponentType } from "react";
import Link from "next/link";

import { PageShell } from "@/src/components/layout/PageShell";
import { CopilotSidebar } from "@/src/components/sidebar/CopilotSidebar";
import { LearningWorkspace } from "@/src/components/workspace/LearningWorkspace";
import { getRunStatusLabel } from "@/src/lib/localization";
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

const LAST_ACTIVE_RUN_STORAGE_KEY = "homepage:last-active-run-id";
const HOMEPAGE_DRAFT_STORAGE_KEY = "homepage:draft";
const DEFAULT_DRAFT = "我在数据结构里的树和图部分比较薄弱，想在期末前拿到一套聚焦复习学习包。";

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
  const [draft, setDraft] = useState(() => {
    if (typeof window === "undefined") {
      return DEFAULT_DRAFT;
    }

    return window.localStorage.getItem(HOMEPAGE_DRAFT_STORAGE_KEY) ?? DEFAULT_DRAFT;
  });
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [isCancelling, setIsCancelling] = useState(false);
  const [run, setRun] = useState<RunSnapshot | null>(null);
  const [streamState, setStreamState] = useState("未连接");
  const [errorMessage, setErrorMessage] = useState("");
  const [lastSubmittedPrompt, setLastSubmittedPrompt] = useState("");
  const [sidebarMessages, setSidebarMessages] = useState<SidebarMessage[]>([]);
  const eventSourceRef = useRef<EventSource | null>(null);
  const cancelledRunIdRef = useRef<string | null>(null);
  const isMountedRef = useRef(false);
  const activeRunIdRef = useRef<string | null>(null);
  const activeRunVersionRef = useRef(0);
  const submitLockRef = useRef(false);
  const hasInteractedWithDraftRef = useRef(false);

  const composerMode: ComposerMode = run ? "followup" : "create";

  useEffect(() => {
    isMountedRef.current = true;

    return () => {
      isMountedRef.current = false;
      activeRunIdRef.current = null;
      eventSourceRef.current?.close();
    };
  }, []);

  useEffect(() => {
    if (draft && (draft !== DEFAULT_DRAFT || hasInteractedWithDraftRef.current)) {
      window.localStorage.setItem(HOMEPAGE_DRAFT_STORAGE_KEY, draft);
      return;
    }

    window.localStorage.removeItem(HOMEPAGE_DRAFT_STORAGE_KEY);
  }, [draft]);

  useEffect(() => {
    const savedRunId = window.localStorage.getItem(LAST_ACTIVE_RUN_STORAGE_KEY);
    if (!savedRunId) {
      return;
    }

    const recoveryVersion = activateRun(savedRunId);
    void (async () => {
      try {
        const nextSnapshot = await getRunSnapshot(savedRunId);
        if (!isCurrentRun(savedRunId, recoveryVersion)) {
          return;
        }

        const runEvents = await getRunEvents(savedRunId);
        if (!isCurrentRun(savedRunId, recoveryVersion)) {
          return;
        }

        setRun(nextSnapshot);
        setSidebarMessages((current) =>
          mergeSidebarMessages(buildSidebarMessagesFromEvents(runEvents.events), current),
        );
        setLastSubmittedPrompt(nextSnapshot.sidebar_summary?.input_summary ?? "");

        if (!isTerminalRunStatus(nextSnapshot.status)) {
          connectToRun(savedRunId);
        } else {
          setStreamState(`已恢复任务：${getRunStatusLabel(nextSnapshot.status)}`);
        }
      } catch {
        if (isCurrentRun(savedRunId, recoveryVersion)) {
          activeRunIdRef.current = null;
          window.localStorage.removeItem(LAST_ACTIVE_RUN_STORAGE_KEY);
        }
      }
    })();
  }, []);

  function activateRun(runId: string | null) {
    activeRunIdRef.current = runId;
    activeRunVersionRef.current += 1;
    return activeRunVersionRef.current;
  }

  function getRunVersion(runId: string) {
    if (activeRunIdRef.current !== runId) {
      return null;
    }

    return activeRunVersionRef.current;
  }

  function isCurrentRun(runId: string, version: number) {
    return isMountedRef.current && activeRunIdRef.current === runId && activeRunVersionRef.current === version;
  }

  async function refreshRunSnapshot(runId: string, version: number) {
    const nextSnapshot = await getRunSnapshot(runId);
    if (!isCurrentRun(runId, version)) {
      return null;
    }

    setRun(nextSnapshot);
    window.localStorage.setItem(LAST_ACTIVE_RUN_STORAGE_KEY, runId);
    return nextSnapshot;
  }

  async function hydrateTutorMessages(runId: string, version: number) {
    const runEvents = await getRunEvents(runId);
    if (!isCurrentRun(runId, version)) {
      return;
    }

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
        const currentVersion = getRunVersion(runId);
        if (currentVersion === null) {
          return;
        }

        void handleStreamMessage(runId, currentVersion, message).catch((error: unknown) => {
          if (!isCurrentRun(runId, currentVersion)) {
            return;
          }

          const nextMessage = error instanceof Error ? error.message : "处理学习任务更新失败。";
          setErrorMessage(nextMessage);
        });
      },
      () => {
        if (!isMountedRef.current || activeRunIdRef.current !== runId) {
          return;
        }

        setStreamState("SSE 已连接");
      },
      () => {
        if (!isMountedRef.current || activeRunIdRef.current !== runId) {
          return;
        }

        if (cancelledRunIdRef.current === runId) {
          setStreamState("SSE 已关闭");
          return;
        }

        setStreamState("SSE 连接异常");
      },
    );
  }

  async function handleStreamMessage(runId: string, version: number, message: SseMessage) {
    if (!isCurrentRun(runId, version)) {
      return;
    }

    setStreamState(`收到事件：${message.event}`);

    if (message.event === "run_cancelled") {
      cancelledRunIdRef.current = runId;
      setIsCancelling(false);
      closeRunStream();
      const nextSnapshot = await refreshRunSnapshot(runId, version);
      if (!nextSnapshot) {
        return;
      }

      activateRun(null);
      window.localStorage.removeItem(LAST_ACTIVE_RUN_STORAGE_KEY);
      setStreamState(`已取消：${nextSnapshot.status}`);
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
        const nextSnapshot = await refreshRunSnapshot(runId, version);
        if (!nextSnapshot) {
          return;
        }

        await hydrateTutorMessages(runId, version);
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
      const nextSnapshot = await refreshRunSnapshot(runId, version);
      if (!nextSnapshot) {
        return;
      }

      if (nextSnapshot.status === "cancelling") {
        setIsCancelling(true);
      } else {
        setIsCancelling(false);
      }

      if (isTerminalRunStatus(nextSnapshot.status) && nextSnapshot.status !== "cancelled") {
        closeRunStream();
        setStreamState(`已结束：${nextSnapshot.status}`);
      }

      if (nextSnapshot.status === "cancelled") {
        activateRun(null);
        setRun(null);
        setSidebarMessages([]);
        setLastSubmittedPrompt("");
        window.localStorage.removeItem(LAST_ACTIVE_RUN_STORAGE_KEY);
      }
    }
  }

  async function handleCreateRun() {
    if (submitLockRef.current || isSubmitting) {
      return;
    }

    const nextPrompt = draft.trim();
    if (!nextPrompt) {
      return;
    }

    submitLockRef.current = true;
    activateRun(null);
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
      const nextRunVersion = activateRun(createResponse.run_id);
      const nextSnapshot = await refreshRunSnapshot(createResponse.run_id, nextRunVersion);
      if (!nextSnapshot) {
        return;
      }

      setLastSubmittedPrompt(nextPrompt);
      setDraft("");
      window.localStorage.removeItem(HOMEPAGE_DRAFT_STORAGE_KEY);
      setStreamState(`任务已创建：${createResponse.status}`);
      connectToRun(createResponse.run_id);
    } catch (error) {
      if (!isMountedRef.current) {
        return;
      }

      const nextMessage = error instanceof Error ? error.message : "创建学习任务失败。";
      setErrorMessage(nextMessage);
    } finally {
      submitLockRef.current = false;
      if (isMountedRef.current) {
        setIsSubmitting(false);
      }
    }
  }

  async function handleFollowupSubmit() {
    if (submitLockRef.current || isSubmitting) {
      return;
    }

    const nextPrompt = draft.trim();
    if (!run || !nextPrompt) {
      return;
    }

    submitLockRef.current = true;
    setIsSubmitting(true);
    setErrorMessage("");
    const optimisticMessageId = `student-question-${Date.now()}`;
    try {
      setSidebarMessages((current) => [
        ...current,
        {
          id: optimisticMessageId,
          role: "student",
          text: nextPrompt,
        },
      ]);

      const response = await submitRunFollowup(run.run_id, {
        message: nextPrompt,
        mode: "tutor_question",
      });
      if (!isMountedRef.current || activeRunIdRef.current !== run.run_id) {
        if (isMountedRef.current) {
          setSidebarMessages((current) => current.filter((message) => message.id !== optimisticMessageId));
        }
        return;
      }

      setLastSubmittedPrompt(nextPrompt);
      setDraft("");
      setStreamState(`追问已接收：${response.status}`);
      connectToRun(run.run_id);
    } catch (error) {
      if (!isMountedRef.current) {
        return;
      }

      const nextMessage = error instanceof Error ? error.message : "发送追问失败。";
      setSidebarMessages((current) => current.filter((message) => message.id !== optimisticMessageId));
      setErrorMessage(nextMessage);
    } finally {
      submitLockRef.current = false;
      if (isMountedRef.current) {
        setIsSubmitting(false);
      }
    }
  }

  function handleStartNewRun() {
    closeRunStream();
    activateRun(null);
    setRun(null);
    setSidebarMessages([]);
    setLastSubmittedPrompt("");
    setErrorMessage("");
    setIsSubmitting(false);
    setIsCancelling(false);
    cancelledRunIdRef.current = null;
    submitLockRef.current = false;
    setStreamState("准备创建新的学习任务");
    window.localStorage.removeItem(LAST_ACTIVE_RUN_STORAGE_KEY);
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
    setStreamState("正在取消...");

    try {
      const response = await cancelRun(run.run_id);
      if (!isMountedRef.current || activeRunIdRef.current !== run.run_id) {
        return;
      }

      setStreamState(response.message ?? `正在取消：${response.status}`);
      const currentVersion = getRunVersion(run.run_id);
      if (currentVersion === null) {
        return;
      }

      const nextSnapshot = await refreshRunSnapshot(run.run_id, currentVersion);
      if (!nextSnapshot) {
        return;
      }

      if (nextSnapshot.status === "cancelled") {
        cancelledRunIdRef.current = run.run_id;
        setIsCancelling(false);
        closeRunStream();
        activateRun(null);
        setRun(null);
        setSidebarMessages([]);
        setLastSubmittedPrompt("");
        window.localStorage.removeItem(LAST_ACTIVE_RUN_STORAGE_KEY);
        setStreamState("已取消");
      }
    } catch (error) {
      if (!isMountedRef.current) {
        return;
      }

      const nextMessage = error instanceof Error ? error.message : "取消学习任务失败。";
      setErrorMessage(nextMessage);
      setIsCancelling(false);
      const currentVersion = getRunVersion(run.run_id);
      if (currentVersion !== null) {
        await refreshRunSnapshot(run.run_id, currentVersion);
      }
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
      throw new Error(response.message || "卡片刷新请求未被接受。");
    }

    const currentVersion = getRunVersion(request.runId);
    if (currentVersion === null) {
      return;
    }

    await refreshRunSnapshot(request.runId, currentVersion);
  }

  const currentStageId = run?.current_stage;
  const currentStageCards: ResourceCard[] = currentStageId ? (run?.cards_by_stage?.[currentStageId] ?? []) : [];
  const canCancel =
    Boolean(run?.run_id) &&
    !isSubmitting &&
    !isCancelling &&
    !isTerminalRunStatus(run?.status);
  const handleDraftChange = (value: string) => {
    hasInteractedWithDraftRef.current = true;
    setDraft(value);
  };
  const inputSummary = run?.sidebar_summary?.input_summary ?? lastSubmittedPrompt;
  const events = run?.sidebar_summary?.latest_key_events ?? [];
  const generatedCardCount = Object.values(run?.cards_by_stage ?? {}).reduce(
    (total, cards) => total + cards.length,
    0,
  );
  const stageCount = run?.learning_path?.stages?.length ?? 0;
  const knowledgeUnitCount = run?.retrieval_snapshot_summary?.unit_count ?? 0;
  const riskLevel = run?.assessment_summary?.learning_risk_level ?? "画像分析中";

  return (
    <div className={styles.page}>
      <header className={styles.topBar}>
        <div className={styles.brandLockup}>
          <span className={styles.brandMark}>DS</span>
          <div>
            <p className={styles.brandName}>数据结构个性化学习系统</p>
            <p className={styles.brandMeta}>RAG + 多智能体编排的数据结构学习原型</p>
          </div>
        </div>
        <nav aria-label="Demo navigation" className={styles.navActions}>
          <Link className={styles.navLink} href="/runs">任务历史</Link>
          {run?.run_id ? <Link className={styles.navLink} href={`/runs/${run.run_id}`}>查看任务详情</Link> : null}
          {run?.run_id ? (
            <Link className={styles.navLink} href={`/runs/${run.run_id}/profile`}>
              查看学习者画像
            </Link>
          ) : null}
          <button className={styles.cancelButton} disabled={!canCancel} onClick={handleCancelRun} type="button">
            {isCancelling || run?.status === "cancelling" ? "取消中..." : "取消任务"}
          </button>
        </nav>
      </header>

      <section className={styles.showcase} aria-labelledby="innovation-heading">
        <div className={styles.heroCopy}>
          <p className={styles.eyebrow}>产品创新展示</p>
          <h1 className={styles.headline} id="innovation-heading">
            一个会随着学生反馈持续进化的学习系统
          </h1>
          <p className={styles.lead}>
            面向数据结构学习场景，这个系统把 RAG 知识检索与多智能体任务编排串成完整闭环：
            先诊断学生，再规划路径、生成资源、接收反馈，并基于更新后的画像继续动态调整。
          </p>
          <div className={styles.loopRail} aria-label="个性化学习闭环">
            {["诊断", "规划", "生成", "练习", "反馈", "动态调整"].map((step) => (
              <span className={styles.loopStep} key={step}>{step}</span>
            ))}
          </div>
        </div>
        <aside className={styles.proofPanel} aria-label="实时产品证据">
          <p className={styles.eyebrow}>实时证据看板</p>
          <h2 className={styles.proofTitle}>个性化学习闭环信号</h2>
          <p className={styles.proofText}>
            下方工作台就是比赛演示主界面：每一个学习任务都会实时呈现画像、路径、检索、
            卡片生成、Tutor 追问和评估信号。
          </p>
          <div className={styles.metricGrid}>
            <div className={styles.metric}>
              <span className={styles.metricValue}>{run?.status ? getRunStatusLabel(run.status) : "空闲"}</span>
              <span className={styles.metricLabel}>任务状态</span>
            </div>
            <div className={styles.metric}>
              <span className={styles.metricValue}>{stageCount}</span>
              <span className={styles.metricLabel}>规划阶段数</span>
            </div>
            <div className={styles.metric}>
              <span className={styles.metricValue}>{generatedCardCount}</span>
              <span className={styles.metricLabel}>已生成卡片</span>
            </div>
            <div className={styles.metric}>
              <span className={styles.metricValue}>{knowledgeUnitCount}</span>
              <span className={styles.metricLabel}>知识单元数</span>
            </div>
            <div className={styles.metric}>
              <span className={styles.metricValue}>{riskLevel}</span>
              <span className={styles.metricLabel}>学习风险</span>
            </div>
            <div className={styles.metric}>
              <span className={styles.metricValue}>{streamState}</span>
              <span className={styles.metricLabel}>SSE 通道</span>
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
            onDraftChange={handleDraftChange}
            onSubmit={handleSubmit}
            onStartNewRun={handleStartNewRun}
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
