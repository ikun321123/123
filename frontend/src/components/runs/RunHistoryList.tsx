import type { RunSummary } from "@/src/lib/types";

import { RunHistoryListItem } from "./RunHistoryListItem";
import styles from "./run-history.module.css";

interface RunHistoryListProps {
  runs: RunSummary[];
}

export function RunHistoryList({ runs }: RunHistoryListProps) {
  if (!runs.length) {
    return (
      <section className={styles.emptyState}>
        <h2 className={styles.emptyTitle}>No learning runs recorded yet.</h2>
        <p className={styles.emptyText}>
          Start a new workspace run to capture status, task progress, and event history here.
        </p>
      </section>
    );
  }

  return (
    <section aria-label="Run history" className={styles.list}>
      {runs.map((run) => (
        <RunHistoryListItem key={run.run_id} run={run} />
      ))}
    </section>
  );
}
