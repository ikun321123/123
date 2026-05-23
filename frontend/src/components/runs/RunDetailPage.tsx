import Link from "next/link";

import type { RunEventRecord, RunSnapshot, RunTaskRecord } from "@/src/lib/types";

interface RunDetailPageProps {
  run: RunSnapshot;
  events: RunEventRecord[];
  tasks: RunTaskRecord[];
}

function formatTimestamp(value?: string | null): string | null {
  return value ?? null;
}

export function RunDetailPage({ run, events, tasks }: RunDetailPageProps) {
  return (
    <main style={{ padding: "32px", display: "grid", gap: "24px" }}>
      <header style={{ display: "grid", gap: "8px" }}>
        <p style={{ margin: 0, fontSize: "14px", color: "#4b5563" }}>Run detail</p>
        <h1 style={{ margin: 0 }}>{run.run_id}</h1>
        <p style={{ margin: 0 }}>Status: {run.status}</p>
        <p style={{ margin: 0 }}>Current stage: {run.current_stage}</p>
      </header>

      <section aria-labelledby="run-summary-heading" style={{ display: "grid", gap: "8px" }}>
        <h2 id="run-summary-heading" style={{ margin: 0 }}>
          Summary
        </h2>
        <p style={{ margin: 0 }}>Created: {formatTimestamp(run.created_at) ?? "Unknown"}</p>
        <p style={{ margin: 0 }}>Updated: {formatTimestamp(run.updated_at) ?? "Unknown"}</p>
      </section>

      <section aria-labelledby="run-events-heading" style={{ display: "grid", gap: "12px" }}>
        <h2 id="run-events-heading" style={{ margin: 0 }}>
          Events
        </h2>
        {events.length ? (
          <ul style={{ margin: 0, paddingLeft: "20px" }}>
            {events.map((event) => (
              <li key={event.event_id}>
                <strong>{event.event_type}</strong>
                {event.created_at ? ` - ${event.created_at}` : ""}
              </li>
            ))}
          </ul>
        ) : (
          <p style={{ margin: 0 }}>No events recorded yet.</p>
        )}
      </section>

      <section aria-labelledby="run-tasks-heading" style={{ display: "grid", gap: "12px" }}>
        <h2 id="run-tasks-heading" style={{ margin: 0 }}>
          Tasks
        </h2>
        {tasks.length ? (
          <ul style={{ margin: 0, paddingLeft: "20px" }}>
            {tasks.map((task) => (
              <li key={task.task_id}>
                <strong>{task.task_type}</strong> - {task.status}
              </li>
            ))}
          </ul>
        ) : (
          <p style={{ margin: 0 }}>No tasks recorded yet.</p>
        )}
      </section>

      <footer style={{ display: "flex", gap: "16px", flexWrap: "wrap" }}>
        <Link href="/">Back to workspace</Link>
        <Link href={`/runs/${run.run_id}/profile`}>View learner profile</Link>
      </footer>
    </main>
  );
}
