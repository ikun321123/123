import type { StudentProfileHistoryEntry } from "@/src/lib/types";
import { formatProfileValue, getProfileFieldLabel, getProfileSourceLabel } from "@/src/lib/localization";
import styles from "./learner-profile.module.css";

interface ProfileChangeCompareProps {
  history: StudentProfileHistoryEntry[];
}

export function ProfileChangeCompare({ history }: ProfileChangeCompareProps) {
  const latestEntry = [...history].reverse().find((entry) => entry.changes?.length);
  const changes = latestEntry?.changes ?? [];

  return (
    <section className={styles.changeCompareShell} aria-labelledby="profile-change-heading">
      <div className={styles.assessmentHeader}>
        <div>
          <p className={styles.graphEyebrow}>最近调整</p>
          <h2 id="profile-change-heading" className={styles.historyTitle}>
            画像变化对比
          </h2>
        </div>
        {latestEntry ? (
          <p className={styles.meta}>
            {getProfileSourceLabel(latestEntry.source)} - {latestEntry.updated_at}
          </p>
        ) : null}
      </div>

      {changes.length ? (
        <div className={styles.changeGrid}>
          {changes.map((change) => (
            <article className={styles.changeCard} key={`${change.field}-${formatProfileValue(change.next_value)}`}>
              <p className={styles.changeField}>{getProfileFieldLabel(change.field)}</p>
              <div className={styles.changeColumns}>
                <div>
                  <span>调整前</span>
                  <strong>{formatProfileValue(change.previous_value)}</strong>
                </div>
                <div>
                  <span>调整后</span>
                  <strong>{formatProfileValue(change.next_value)}</strong>
                </div>
              </div>
            </article>
          ))}
        </div>
      ) : (
        <p className={styles.historyText}>
          暂时还没有前后变化记录。等练习作答、反馈或追问真正更新画像后，这里会显示最新变化。
        </p>
      )}
    </section>
  );
}
