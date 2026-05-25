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
        <h2 className={styles.emptyTitle}>还没有记录任何学习任务。</h2>
        <p className={styles.emptyText}>
          启动一个新的学习任务后，这里会自动沉淀状态、编排进度和事件轨迹。
        </p>
      </section>
    );
  }

  return (
    <section aria-label="任务历史" className={styles.list}>
      {runs.map((run) => (
        <RunHistoryListItem key={run.run_id} run={run} />
      ))}
    </section>
  );
}
