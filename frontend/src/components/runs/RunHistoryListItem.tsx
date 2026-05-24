import Link from "next/link";

import type { RunSummary } from "@/src/lib/types";

import styles from "./run-history.module.css";

interface RunHistoryListItemProps {
  run: RunSummary;
}

function formatTimestamp(value?: string | null) {
  return value ?? "Not available yet";
}

export function RunHistoryListItem({ run }: RunHistoryListItemProps) {
  return (
    <article className={styles.runCard}>
      <div className={styles.runCardHeader}>
        <div>
          <p className={styles.runLabel}>Learning case</p>
          <h2 className={styles.runTitle}>{run.run_id}</h2>
        </div>
        <span className={styles.statusBadge}>{run.status}</span>
      </div>
      <dl className={styles.runMetaGrid}>
        <div className={styles.runMetaItem}>
          <dt className={styles.runMetaLabel}>Current stage</dt>
          <dd className={styles.runMetaValue}>{run.current_stage ?? "Waiting to start"}</dd>
        </div>
        <div className={styles.runMetaItem}>
          <dt className={styles.runMetaLabel}>Updated</dt>
          <dd className={styles.runMetaValue}>{formatTimestamp(run.updated_at)}</dd>
        </div>
        <div className={styles.runMetaItem}>
          <dt className={styles.runMetaLabel}>Created</dt>
          <dd className={styles.runMetaValue}>{formatTimestamp(run.created_at)}</dd>
        </div>
      </dl>
      <Link className={styles.detailLink} href={`/runs/${run.run_id}`}>
        Open evidence center
      </Link>
    </article>
  );
}
