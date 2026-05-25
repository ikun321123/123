import type { StudentProfileHistoryEntry } from "@/src/lib/types";
import { formatProfileValue, getProfileFieldLabel, getProfileSourceLabel } from "@/src/lib/localization";

import styles from "./learner-profile.module.css";

interface ProfileHistoryListProps {
  history: StudentProfileHistoryEntry[];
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
            {getProfileSourceLabel(entry.source)} · {entry.updated_at}
          </p>
          {entry.changes?.length ? (
            entry.changes.map((change) => (
              <p className={styles.historyText} key={`${entry.updated_at}-${change.field}`}>
                {getProfileFieldLabel(change.field)}：{formatProfileValue(change.previous_value)} {"->"} {formatProfileValue(change.next_value)}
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
