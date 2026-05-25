import type { AssessmentSummary } from "@/src/lib/types";
import { getCardTypeLabel, getDiagnosisStatusLabel, getLearningRiskLabel } from "@/src/lib/localization";

import { AssessmentAdjustmentList } from "./AssessmentAdjustmentList";
import { AssessmentMetricCard } from "./AssessmentMetricCard";
import styles from "./learner-profile.module.css";

interface AssessmentPanelProps {
  assessment: AssessmentSummary | null;
}

function formatMetric(value: number | null) {
  if (value === null || value === undefined) {
    return "暂无";
  }
  return value.toFixed(2);
}

export function AssessmentPanel({ assessment }: AssessmentPanelProps) {
  if (!assessment) {
    return (
      <section className={styles.assessmentShell}>
        <h2 className={styles.historyTitle}>学习效果评估</h2>
        <p className={styles.emptyText}>当前还没有评估结果。</p>
      </section>
    );
  }

  return (
    <section className={styles.assessmentShell}>
      <div className={styles.assessmentHeader}>
        <div>
          <p className={styles.eyebrow}>学习评估</p>
          <h2 className={styles.historyTitle}>学习效果评估</h2>
        </div>
        <p className={styles.meta}>更新时间：{assessment.updated_at ?? "暂未生成"}</p>
      </div>

      <div className={styles.metricGrid}>
        <AssessmentMetricCard label="知识掌握度" value={formatMetric(assessment.knowledge_mastery)} />
        <AssessmentMetricCard label="资源匹配度" value={formatMetric(assessment.resource_fit_score)} />
        <AssessmentMetricCard label="学习风险" value={getLearningRiskLabel(assessment.learning_risk_level)} />
        <AssessmentMetricCard label="诊断状态" value={getDiagnosisStatusLabel(assessment.diagnosis_status)} />
      </div>

      {assessment.diagnosis_status === "pending" ? (
        <p className={styles.pendingText}>诊断生成中</p>
      ) : null}

      {assessment.llm_diagnosis ? (
        <div className={styles.assessmentBlock}>
          <p className={styles.historyTitle}>智能诊断</p>
          <p className={styles.emptyText}>{assessment.llm_diagnosis}</p>
        </div>
      ) : null}

      <div className={styles.assessmentBlock}>
        <p className={styles.historyTitle}>调整建议</p>
        <AssessmentAdjustmentList adjustments={assessment.recommended_plan_adjustments} />
      </div>

      {assessment.recommended_resource_types.length ? (
        <div className={styles.assessmentBlock}>
          <p className={styles.historyTitle}>推荐资源</p>
          <p className={styles.emptyText}>
            {assessment.recommended_resource_types.map((type) => getCardTypeLabel(type as never)).join("、")}
          </p>
        </div>
      ) : null}
    </section>
  );
}
