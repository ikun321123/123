import type { ReactNode } from "react";

import styles from "./page-shell.module.css";

interface PageShellProps {
  sidebar: ReactNode;
  workspace: ReactNode;
}

export function PageShell({ sidebar, workspace }: PageShellProps) {
  return (
    <div className={styles.page}>
      <aside className={styles.sidebar}>{sidebar}</aside>
      <main className={styles.workspace}>{workspace}</main>
    </div>
  );
}

