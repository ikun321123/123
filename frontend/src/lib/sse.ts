import type { SseMessage } from "./types";

export function connectRunStream(
  runId: string,
  onMessage: (message: SseMessage) => void,
  onOpen?: () => void,
  onError?: () => void,
): EventSource {
  const source = new EventSource(`http://127.0.0.1:8000/api/runs/${runId}/stream`);

  source.onopen = () => {
    onOpen?.();
  };

  const eventNames = [
    "run_created",
    "run_status",
    "profile_ready",
    "profile_updated",
    "snapshot_frozen",
    "path_ready",
    "card_ready",
    "card_failed",
    "card_regeneration_started",
    "tutor_answer_ready",
    "run_failed",
    "run_completed",
    "run_cancelled",
    "heartbeat",
  ];

  for (const eventName of eventNames) {
    source.addEventListener(eventName, (event) => {
      const message = event as MessageEvent<string>;
      onMessage({
        event: eventName,
        data: JSON.parse(message.data) as Record<string, unknown>,
      });
    });
  }

  source.onerror = () => {
    onError?.();
  };

  return source;
}
