import type { AssessmentSummary } from "@/src/lib/types";

import { AssessmentAdjustmentList } from "./AssessmentAdjustmentList";
import { AssessmentMetricCard } from "./AssessmentMetricCard";
import styles from "./learner-profile.module.css";

interface AssessmentPanelProps {
  assessment: AssessmentSummary | null;
}

function formatMetric(value: number | null) {
  if (value === null || value === undefined) {
    return "N/A";
  }
  return value.toFixed(2);
}

export function AssessmentPanel({ assessment }: AssessmentPanelProps) {
  if (!assessment) {
    return (
      <section className={styles.assessmentShell}>
        <h2 className={styles.historyTitle}>Learning Effect Assessment</h2>
        <p className={styles.emptyText}>Assessment data is not available yet.</p>
      </section>
    );
  }

  return (
    <section className={styles.assessmentShell}>
      <div className={styles.assessmentHeader}>
        <div>
          <p className={styles.eyebrow}>Assessment</p>
          <h2 className={styles.historyTitle}>Learning Effect Assessment</h2>
        </div>
        <p className={styles.meta}>Updated: {assessment.updated_at ?? "Not available"}</p>
      </div>

      <div className={styles.metricGrid}>
        <AssessmentMetricCard label="Knowledge mastery" value={formatMetric(assessment.knowledge_mastery)} />
        <AssessmentMetricCard label="Resource fit score" value={formatMetric(assessment.resource_fit_score)} />
        <AssessmentMetricCard label="Learning risk" value={assessment.learning_risk_level ?? "N/A"} />
        <AssessmentMetricCard label="Diagnosis status" value={assessment.diagnosis_status ?? "N/A"} />
      </div>

      {assessment.diagnosis_status === "pending" ? (
        <p className={styles.pendingText}>Diagnosis pending</p>
      ) : null}

      {assessment.llm_diagnosis ? (
        <div className={styles.assessmentBlock}>
          <p className={styles.historyTitle}>AI diagnosis</p>
          <p className={styles.emptyText}>{assessment.llm_diagnosis}</p>
        </div>
      ) : null}

      <div className={styles.assessmentBlock}>
        <p className={styles.historyTitle}>Adjustment suggestions</p>
        <AssessmentAdjustmentList adjustments={assessment.recommended_plan_adjustments} />
      </div>
    </section>
  );
}
