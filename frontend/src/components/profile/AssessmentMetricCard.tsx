import styles from "./learner-profile.module.css";

interface AssessmentMetricCardProps {
  label: string;
  value: string;
}

export function AssessmentMetricCard({ label, value }: AssessmentMetricCardProps) {
  return (
    <div className={styles.metricCard}>
      <p className={styles.metricLabel}>{label}</p>
      <p className={styles.metricValue}>{value}</p>
    </div>
  );
}
