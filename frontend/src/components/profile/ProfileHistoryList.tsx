import type { StudentProfileHistoryEntry } from "@/src/lib/types";

import styles from "./learner-profile.module.css";

interface ProfileHistoryListProps {
  history: StudentProfileHistoryEntry[];
}

function formatValue(value: string | string[]) {
  return Array.isArray(value) ? value.join("、") : value;
}

export function ProfileHistoryList({ history }: ProfileHistoryListProps) {
  if (!history.length) {
    return <p className={styles.historyText}>暂时还没有画像更新记录。</p>;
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
                {change.field}：{formatValue(change.previous_value)} {"->"} {formatValue(change.next_value)}
              </p>
            ))
          ) : (
            <p className={styles.historyText}>已保存新的画像快照。</p>
          )}
        </article>
      ))}
    </div>
  );
}
