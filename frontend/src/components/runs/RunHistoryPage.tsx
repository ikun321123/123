import Link from "next/link";

import type { RunSummary } from "@/src/lib/types";

import { RunHistoryList } from "./RunHistoryList";
import styles from "./run-history.module.css";

interface RunHistoryPageProps {
  runs: RunSummary[];
}

export function RunHistoryPage({ runs }: RunHistoryPageProps) {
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
      <RunHistoryList runs={runs} />
      <div className={styles.footerLink}>
        <Link href="/">返回学习工作台</Link>
      </div>
    </main>
  );
}
