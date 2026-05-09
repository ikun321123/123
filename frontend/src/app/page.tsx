"use client";

import { useEffect, useRef, useState } from "react";

import { PageShell } from "@/src/components/layout/PageShell";
import { CopilotSidebar } from "@/src/components/sidebar/CopilotSidebar";
import { LearningWorkspace } from "@/src/components/workspace/LearningWorkspace";
import { createRun, getRunSnapshot } from "@/src/lib/api";
import { connectRunStream } from "@/src/lib/sse";
import type { ResourceCard, RunSnapshot } from "@/src/lib/types";

function buildIdempotencyKey() {
  return `frontend-${Date.now()}`;
}

export default function HomePage() {
  const [draft, setDraft] = useState("我数据结构里树和图很弱，准备期末，想补基础再刷题。");
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [run, setRun] = useState<RunSnapshot | null>(null);
  const [streamState, setStreamState] = useState("未连接");
  const [errorMessage, setErrorMessage] = useState("");
  const eventSourceRef = useRef<EventSource | null>(null);

  useEffect(() => {
    return () => {
      eventSourceRef.current?.close();
    };
  }, []);

  async function handleCreateRun() {
    setIsSubmitting(true);
    setErrorMessage("");
    try {
      const createResponse = await createRun(
        {
          user_input: draft,
          goal_type: "final-exam",
          time_budget: "7_days",
          preferred_resource_style: ["explanation", "quiz", "code-demo"],
          course_scope: ["tree", "graph", "sorting"],
        },
        buildIdempotencyKey(),
      );

      const snapshot = await getRunSnapshot(createResponse.run_id);
      setRun(snapshot);
      setStreamState(`已创建：${createResponse.status}`);

      eventSourceRef.current?.close();
      eventSourceRef.current = connectRunStream(
        createResponse.run_id,
        async (message) => {
          setStreamState(`已接收：${message.event}`);
          if (
            message.event === "run_status" ||
            message.event === "profile_ready" ||
            message.event === "snapshot_frozen" ||
            message.event === "path_ready" ||
            message.event === "card_ready" ||
            message.event === "run_completed"
          ) {
            const nextSnapshot = await getRunSnapshot(createResponse.run_id);
            setRun(nextSnapshot);
          }
        },
        () => setStreamState("SSE 已连接"),
        () => setStreamState("SSE 连接异常"),
      );
    } catch (error) {
      const nextMessage = error instanceof Error ? error.message : "创建学习包失败";
      setErrorMessage(nextMessage);
    } finally {
      setIsSubmitting(false);
    }
  }

  const currentStageId = run?.current_stage;
  const currentStageCards: ResourceCard[] = currentStageId
    ? (run?.cards_by_stage?.[currentStageId] ?? [])
    : [];

  return (
    <PageShell
      sidebar={
        <CopilotSidebar
          inputSummary={run?.sidebar_summary?.input_summary ?? ""}
          events={run?.sidebar_summary?.latest_key_events ?? []}
          draft={draft}
          isSubmitting={isSubmitting}
          errorMessage={errorMessage}
          streamState={streamState}
          onDraftChange={setDraft}
          onSubmit={handleCreateRun}
        />
      }
      workspace={<LearningWorkspace run={run} currentStageCards={currentStageCards} streamState={streamState} />}
    />
  );
}
