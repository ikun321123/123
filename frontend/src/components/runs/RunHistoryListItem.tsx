import Link from "next/link";

import type { RunSummary } from "@/src/lib/types";

import styles from "./run-history.module.css";

interface RunHistoryListItemProps {
  run: RunSummary;
}

function formatTimestamp(value?: string | null) {
  return value ?? "暂未生成";
}

export function RunHistoryListItem({ run }: RunHistoryListItemProps) {
  return (
    <article className={styles.runCard}>
      <div className={styles.runCardHeader}>
        <div>
          <p className={styles.runLabel}>学习案例</p>
          <h2 className={styles.runTitle}>{run.run_id}</h2>
        </div>
        <span className={styles.statusBadge}>{run.status}</span>
      </div>
      <dl className={styles.runMetaGrid}>
        <div className={styles.runMetaItem}>
          <dt className={styles.runMetaLabel}>当前阶段</dt>
          <dd className={styles.runMetaValue}>{run.current_stage ?? "等待开始"}</dd>
        </div>
        <div className={styles.runMetaItem}>
          <dt className={styles.runMetaLabel}>最近更新</dt>
          <dd className={styles.runMetaValue}>{formatTimestamp(run.updated_at)}</dd>
        </div>
        <div className={styles.runMetaItem}>
          <dt className={styles.runMetaLabel}>创建时间</dt>
          <dd className={styles.runMetaValue}>{formatTimestamp(run.created_at)}</dd>
        </div>
      </dl>
      <Link className={styles.detailLink} href={`/runs/${run.run_id}`}>
        打开运行证据中心
      </Link>
    </article>
  );
}
