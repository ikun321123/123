import type { StudentProfileHistoryEntry } from "@/src/lib/types";

import styles from "./learner-profile.module.css";

interface ProfileHistoryListProps {
  history: StudentProfileHistoryEntry[];
}

function formatValue(value: string | string[]) {
  return Array.isArray(value) ? value.join(", ") : value;
}

export function ProfileHistoryList({ history }: ProfileHistoryListProps) {
  if (!history.length) {
    return <p className={styles.historyText}>No profile updates recorded yet.</p>;
  }

  return (
    <div className={styles.historyList}>
      {history.map((entry) => (
        <article className={styles.historyItem} key={`${entry.updated_at}-${entry.source}`}>
          <p className={styles.historyMeta}>
            {entry.source} · {entry.updated_at}
          </p>
          {entry.changes?.length ? (
            entry.changes.map((change) => (
              <p className={styles.historyText} key={`${entry.updated_at}-${change.field}`}>
                {change.field}: {formatValue(change.previous_value)} -&gt; {formatValue(change.next_value)}
              </p>
            ))
          ) : (
            <p className={styles.historyText}>Profile snapshot saved.</p>
          )}
        </article>
      ))}
    </div>
  );
}
