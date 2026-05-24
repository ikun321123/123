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
        <p className={styles.eyebrow}>Learning case library</p>
        <h1 className={styles.title}>Every run becomes a reusable proof of personalization.</h1>
        <p className={styles.subtitle}>
          Review the cases behind the demo: each record keeps its status, event trail,
          task progress, and links back to the learner profile evidence.
        </p>
      </header>
      <RunHistoryList runs={runs} />
      <div className={styles.footerLink}>
        <Link href="/">Back to workspace</Link>
      </div>
    </main>
  );
}
