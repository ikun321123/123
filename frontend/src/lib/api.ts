import type { CreateRunPayload, CreateRunResponse, RunSnapshot } from "./types";

const API_BASE = "http://127.0.0.1:8000";

export async function createRun(
  payload: CreateRunPayload,
  idempotencyKey: string,
): Promise<CreateRunResponse> {
  const response = await fetch(`${API_BASE}/api/runs`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      "Idempotency-Key": idempotencyKey,
    },
    body: JSON.stringify(payload),
  });

  if (!response.ok) {
    throw new Error(`创建学习包失败：${response.status}`);
  }

  return (await response.json()) as CreateRunResponse;
}

export async function getRunSnapshot(runId: string): Promise<RunSnapshot> {
  const response = await fetch(`${API_BASE}/api/runs/${runId}`, {
    cache: "no-store",
  });

  if (!response.ok) {
    throw new Error(`获取学习包快照失败：${response.status}`);
  }

  return (await response.json()) as RunSnapshot;
}

export function getRunStreamUrl(runId: string): string {
  return `${API_BASE}/api/runs/${runId}/stream`;
}

