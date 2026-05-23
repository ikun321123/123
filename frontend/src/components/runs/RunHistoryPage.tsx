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
        <p className={styles.eyebrow}>Recent Runs</p>
        <h1 className={styles.title}>See the latest learning runs at a glance.</h1>
        <p className={styles.subtitle}>
          Open a run to inspect its status, event trail, and task progress.
        </p>
      </header>
      <RunHistoryList runs={runs} />
      <div className={styles.footerLink}>
        <Link href="/">Back to workspace</Link>
      </div>
    </main>
  );
}
