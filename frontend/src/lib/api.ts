import type {
  AssessmentSummary,
  CancelRunResponse,
  CreateRunPayload,
  CreateRunResponse,
  FollowupRunPayload,
  FollowupRunResponse,
  PracticeAttemptPayload,
  RegenerateCardPayload,
  RegenerateCardResponse,
  ResourceFeedbackPayload,
  RunEventsResponse,
  RunListResponse,
  RunSnapshot,
  RunTasksResponse,
  StudentProfileSnapshot,
} from "./types";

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
    throw new Error(`Create run failed: ${response.status}`);
  }

  return (await response.json()) as CreateRunResponse;
}

export async function getRunSnapshot(runId: string): Promise<RunSnapshot> {
  const response = await fetch(`${API_BASE}/api/runs/${runId}`, {
    cache: "no-store",
  });

  if (!response.ok) {
    throw new Error(`Get run snapshot failed: ${response.status}`);
  }

  return (await response.json()) as RunSnapshot;
}

export async function listRuns(): Promise<RunListResponse> {
  const response = await fetch(`${API_BASE}/api/runs`, {
    cache: "no-store",
  });

  if (!response.ok) {
    throw new Error(`List runs failed: ${response.status}`);
  }

  return (await response.json()) as RunListResponse;
}

export async function getRunEvents(runId: string): Promise<RunEventsResponse> {
  const response = await fetch(`${API_BASE}/api/runs/${runId}/events`, {
    cache: "no-store",
  });

  if (!response.ok) {
    throw new Error(`Get run events failed: ${response.status}`);
  }

  return (await response.json()) as RunEventsResponse;
}

export async function getRunTasks(runId: string): Promise<RunTasksResponse> {
  const response = await fetch(`${API_BASE}/api/runs/${runId}/tasks`, {
    cache: "no-store",
  });

  if (!response.ok) {
    throw new Error(`Get run tasks failed: ${response.status}`);
  }

  return (await response.json()) as RunTasksResponse;
}

export async function getStudentProfile(studentId: string): Promise<StudentProfileSnapshot> {
  const response = await fetch(`${API_BASE}/api/student-profiles/${studentId}`, {
    cache: "no-store",
  });

  if (!response.ok) {
    throw new Error(`Get student profile failed: ${response.status}`);
  }

  return (await response.json()) as StudentProfileSnapshot;
}

export async function getRunAssessment(runId: string): Promise<AssessmentSummary> {
  const response = await fetch(`${API_BASE}/api/runs/${runId}/assessment`, {
    cache: "no-store",
  });

  if (!response.ok) {
    throw new Error(`Get run assessment failed: ${response.status}`);
  }

  return (await response.json()) as AssessmentSummary;
}

export async function submitPracticeAttempt(
  runId: string,
  payload: PracticeAttemptPayload,
): Promise<AssessmentSummary> {
  const response = await fetch(`${API_BASE}/api/runs/${runId}/practice-attempts`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify(payload),
  });

  if (!response.ok) {
    throw new Error(`Practice attempt failed: ${response.status}`);
  }

  return (await response.json()) as AssessmentSummary;
}

export async function submitResourceFeedback(
  runId: string,
  payload: ResourceFeedbackPayload,
): Promise<AssessmentSummary> {
  const response = await fetch(`${API_BASE}/api/runs/${runId}/resource-feedback`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify(payload),
  });

  if (!response.ok) {
    throw new Error(`Resource feedback failed: ${response.status}`);
  }

  return (await response.json()) as AssessmentSummary;
}

export async function cancelRun(runId: string): Promise<CancelRunResponse> {
  const response = await fetch(`${API_BASE}/api/runs/${runId}/cancel`, {
    method: "POST",
  });

  if (!response.ok) {
    throw new Error(`Cancel run failed: ${response.status}`);
  }

  return (await response.json()) as CancelRunResponse;
}

export async function regenerateCard(
  runId: string,
  payload: RegenerateCardPayload,
): Promise<RegenerateCardResponse> {
  const response = await fetch(`${API_BASE}/api/runs/${runId}/actions/regenerate-card`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify(payload),
  });

  if (!response.ok) {
    throw new Error(`Regenerate card failed: ${response.status}`);
  }

  return (await response.json()) as RegenerateCardResponse;
}

export async function submitRunFollowup(
  runId: string,
  payload: FollowupRunPayload,
): Promise<FollowupRunResponse> {
  const response = await fetch(`${API_BASE}/api/runs/${runId}/followups`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify(payload),
  });

  if (!response.ok) {
    throw new Error(`Followup request failed: ${response.status}`);
  }

  return (await response.json()) as FollowupRunResponse;
}

export function getRunStreamUrl(runId: string): string {
  return `${API_BASE}/api/runs/${runId}/stream`;
}
