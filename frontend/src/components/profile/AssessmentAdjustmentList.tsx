import styles from "./learner-profile.module.css";

interface AssessmentAdjustmentListProps {
  adjustments: string[];
}

export function AssessmentAdjustmentList({ adjustments }: AssessmentAdjustmentListProps) {
  if (!adjustments.length) {
    return <p className={styles.emptyText}>当前还没有调整建议。</p>;
  }

  return (
    <ul className={styles.adjustmentList}>
      {adjustments.map((adjustment) => (
        <li className={styles.adjustmentItem} key={adjustment}>
          {adjustment}
        </li>
      ))}
    </ul>
  );
}
