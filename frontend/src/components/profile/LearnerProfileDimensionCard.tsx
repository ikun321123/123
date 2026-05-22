import type { LearnerProfileDimension } from "@/src/lib/types";

import styles from "./learner-profile.module.css";

interface LearnerProfileDimensionCardProps {
  label: string;
  dimension: LearnerProfileDimension;
}

function formatValue(value: string | string[]) {
  return Array.isArray(value) ? value.join(", ") : value;
}

export function LearnerProfileDimensionCard({
  label,
  dimension,
}: LearnerProfileDimensionCardProps) {
  return (
    <article className={styles.card}>
      <p className={styles.cardLabel}>{label}</p>
      <h2 className={styles.cardValue}>{formatValue(dimension.value)}</h2>
      {dimension.summary ? (
        <p className={styles.cardSummary}>{dimension.summary}</p>
      ) : null}
      {dimension.evidence ? (
        <p className={styles.cardEvidence}>Evidence: {dimension.evidence}</p>
      ) : null}
    </article>
  );
}
