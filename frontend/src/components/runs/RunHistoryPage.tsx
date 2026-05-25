import Link from "next/link";

import type { RunSummary } from "@/src/lib/types";

import { RunHistoryList } from "./RunHistoryList";
import styles from "./run-history.module.css";

interface RunHistoryPageProps {
  runs: RunSummary[];
  errorMessage?: string;
}

export function RunHistoryPage({ runs, errorMessage }: RunHistoryPageProps) {
  return (
    <main className={styles.shell}>
      <header className={styles.hero}>
        <p className={styles.eyebrow}>学习案例库</p>
        <h1 className={styles.title}>每一次学习任务，都是个性化能力的可复用证据。</h1>
        <p className={styles.subtitle}>
          这里沉淀比赛演示背后的案例记录：每个任务都会保留状态、事件轨迹、
          编排任务进度以及对应的学习者画像证据。
        </p>
      </header>
      {errorMessage ? (
        <section className={styles.errorState} aria-live="polite">
          <h2 className={styles.errorTitle}>Run history is temporarily unavailable</h2>
          <p className={styles.errorText}>{errorMessage}</p>
          <p className={styles.errorText}>
            The frontend demo can continue. Once the backend API is back, persisted run records will load here again.
          </p>
        </section>
      ) : null}
      <RunHistoryList runs={runs} />
      <div className={styles.footerLink}>
        <Link href="/">返回学习工作台</Link>
      </div>
    </main>
  );
}
