import type { StudentProfileHistoryEntry } from "@/src/lib/types";
import styles from "./learner-profile.module.css";

interface ProfileChangeCompareProps {
  history: StudentProfileHistoryEntry[];
}

function formatValue(value: string | string[]): string {
  return Array.isArray(value) ? value.join(", ") : value;
}

export function ProfileChangeCompare({ history }: ProfileChangeCompareProps) {
  const latestEntry = [...history].reverse().find((entry) => entry.changes?.length);
  const changes = latestEntry?.changes ?? [];

  return (
    <section className={styles.changeCompareShell} aria-labelledby="profile-change-heading">
      <div className={styles.assessmentHeader}>
        <div>
          <p className={styles.graphEyebrow}>Latest adjustment</p>
          <h2 id="profile-change-heading" className={styles.historyTitle}>
            Profile change comparison
          </h2>
        </div>
        {latestEntry ? (
          <p className={styles.meta}>
            {latestEntry.source} - {latestEntry.updated_at}
          </p>
        ) : null}
      </div>

      {changes.length ? (
        <div className={styles.changeGrid}>
          {changes.map((change) => (
            <article className={styles.changeCard} key={`${change.field}-${formatValue(change.next_value)}`}>
              <p className={styles.changeField}>{change.field}</p>
              <div className={styles.changeColumns}>
                <div>
                  <span>Before</span>
                  <strong>{formatValue(change.previous_value)}</strong>
                </div>
                <div>
                  <span>After</span>
                  <strong>{formatValue(change.next_value)}</strong>
                </div>
              </div>
            </article>
          ))}
        </div>
      ) : (
        <p className={styles.historyText}>
          No before and after profile changes yet. Practice attempts, feedback, or follow-up questions will appear here once they update the profile.
        </p>
      )}
    </section>
  );
}
