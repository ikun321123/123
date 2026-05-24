import Link from "next/link";

import type { RunEventRecord, RunSnapshot, RunTaskRecord } from "@/src/lib/types";
import styles from "./run-detail.module.css";

interface RunDetailPageProps {
  run: RunSnapshot;
  events: RunEventRecord[];
  tasks: RunTaskRecord[];
}

function formatTimestamp(value?: string | null): string | null {
  return value ?? null;
}

export function RunDetailPage({ run, events, tasks }: RunDetailPageProps) {
  const readyTaskCount = tasks.filter((task) => task.status === "succeeded" || task.status === "completed").length;

  return (
    <main className={styles.page}>
      <header className={styles.hero}>
        <div>
          <p className={styles.eyebrow}>Run detail</p>
          <h1 className={styles.title}>Evidence Center</h1>
          <p className={styles.runId}>{run.run_id}</p>
          <p className={styles.subtitle}>
            Observable orchestration trail for the learner profile, retrieval snapshot,
            planning tasks, generated cards, tutor events, and recovery states.
          </p>
        </div>
        <span className={styles.statusBadge}>{run.status}</span>
      </header>

      <section className={styles.summaryGrid} aria-labelledby="run-summary-heading">
        <h2 id="run-summary-heading" className={styles.panelTitle}>
          Summary
        </h2>
        <div className={styles.summaryItem}>
          <p className={styles.summaryLabel}>Status</p>
          <p className={styles.summaryValue}>Status: {run.status}</p>
        </div>
        <div className={styles.summaryItem}>
          <p className={styles.summaryLabel}>Current stage</p>
          <p className={styles.summaryValue}>Current stage: {run.current_stage}</p>
        </div>
        <div className={styles.summaryItem}>
          <p className={styles.summaryLabel}>Created</p>
          <p className={styles.summaryValue}>{formatTimestamp(run.created_at) ?? "Unknown"}</p>
        </div>
        <div className={styles.summaryItem}>
          <p className={styles.summaryLabel}>Task completion</p>
          <p className={styles.summaryValue}>{readyTaskCount}/{tasks.length}</p>
        </div>
      </section>

      <section aria-labelledby="run-events-heading" className={styles.panel}>
        <h2 id="run-events-heading" className={styles.panelTitle}>
          Events
        </h2>
        {events.length ? (
          <ul className={styles.timeline}>
            {events.map((event) => (
              <li className={styles.timelineItem} key={event.event_id}>
                <strong className={styles.eventType}>{event.event_type}</strong>
                <span className={styles.eventMeta}>
                  {event.stage ? `${event.stage} · ` : ""}
                  {event.created_at ?? "No timestamp"}
                </span>
              </li>
            ))}
          </ul>
        ) : (
          <p className={styles.muted}>No events recorded yet.</p>
        )}
      </section>

      <section aria-labelledby="run-tasks-heading" className={styles.panel}>
        <h2 id="run-tasks-heading" className={styles.panelTitle}>
          Tasks
        </h2>
        {tasks.length ? (
          <ul className={styles.taskList}>
            {tasks.map((task) => (
              <li className={styles.taskItem} key={task.task_id}>
                <strong className={styles.taskType}>{task.task_type}</strong>
                <span className={styles.taskMeta}>
                  {task.status} · {task.stage_id}
                  {task.target_card_type ? ` · ${task.target_card_type}` : ""}
                </span>
              </li>
            ))}
          </ul>
        ) : (
          <p className={styles.muted}>No tasks recorded yet.</p>
        )}
      </section>

      <footer className={styles.footer}>
        <Link className={styles.footerLink} href="/">Back to workspace</Link>
        <Link className={styles.footerLink} href={`/runs/${run.run_id}/profile`}>View learner profile</Link>
      </footer>
    </main>
  );
}
