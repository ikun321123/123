import type {
  AssessmentSummary,
  LearnerProfile,
  ResourceFeedbackPayload,
} from "@/src/lib/types";
import { getLearningRiskLabel } from "@/src/lib/localization";

import { AssessmentPanel } from "./AssessmentPanel";
import { LearnerProfileDimensionCard } from "./LearnerProfileDimensionCard";
import { ProfileChangeCompare } from "./ProfileChangeCompare";
import { ProfileHistoryList } from "./ProfileHistoryList";
import { ProfileRadarChart } from "./ProfileRadarChart";
import { ResourceFeedbackForm } from "./ResourceFeedbackForm";
import styles from "./learner-profile.module.css";
import type { StudentProfileHistoryEntry } from "@/src/lib/types";

interface LearnerProfilePageProps {
  learnerProfile: LearnerProfile | null;
  history?: StudentProfileHistoryEntry[];
  assessment: AssessmentSummary | null;
  onSubmitFeedback?: (payload: ResourceFeedbackPayload) => Promise<void>;
  runId: string;
}

const DIMENSION_LABELS: Record<string, string> = {
  major_background: "专业背景",
  learning_goal: "学习目标",
  knowledge_foundation: "知识基础",
  weak_topics: "薄弱主题",
  cognitive_style: "认知风格",
  resource_preference: "资源偏好",
  common_mistakes: "常见错误",
  time_budget: "时间预算",
};

export function LearnerProfilePage({
  learnerProfile,
  history = [],
  assessment,
  onSubmitFeedback,
  runId,
}: LearnerProfilePageProps) {
  if (!learnerProfile) {
    return (
      <section className={styles.page}>
        <header className={styles.header}>
          <p className={styles.eyebrow}>学习者画像</p>
          <h1 className={styles.title}>学习者画像</h1>
          <p className={styles.meta}>任务 ID：{runId}</p>
        </header>
        <div className={styles.emptyState}>
          <p className={styles.emptyTitle}>学习者画像暂未生成</p>
          <p className={styles.emptyText}>
            请先启动或刷新当前学习任务，系统会为该学生准备动态画像快照。
          </p>
        </div>
      </section>
    );
  }

  const dimensions = Object.entries(learnerProfile).filter(
    ([key, value]) => key !== "last_updated_at" && value && typeof value === "object" && "value" in value,
  );
  const weakTopics = learnerProfile.weak_topics?.value;
  const weakTopicCount = Array.isArray(weakTopics) ? weakTopics.length : weakTopics ? 1 : 0;

  return (
    <section className={styles.page}>
      <header className={styles.header}>
        <div>
          <p className={styles.eyebrow}>动态学习档案</p>
          <h1 className={styles.title}>学习者画像</h1>
          <p className={styles.heroText}>
            这个持续更新的学生档案会把输入、Tutor 追问、练习尝试和学习反馈汇总起来，
            驱动下一轮学习调整。
          </p>
          <p className={styles.meta}>任务 ID：{runId}</p>
        </div>
        <p className={styles.meta}>
          最后更新时间：{learnerProfile.last_updated_at ?? "暂未生成"}
        </p>
      </header>

      <div className={styles.dossierStats} aria-label="学习档案信号">
        <div className={styles.statTile}>
          <span>画像维度数</span>
          <strong>{dimensions.length}</strong>
        </div>
        <div className={styles.statTile}>
          <span>薄弱主题数</span>
          <strong>{weakTopicCount}</strong>
        </div>
        <div className={styles.statTile}>
          <span>反馈更新次数</span>
          <strong>{history.length}</strong>
        </div>
        <div className={styles.statTile}>
          <span>风险等级</span>
          <strong>{getLearningRiskLabel(assessment?.learning_risk_level)}</strong>
        </div>
      </div>

      <ProfileRadarChart learnerProfile={learnerProfile} />

      <div className={styles.grid}>
        {dimensions.map(([key, dimension]) => {
          const safeDimension = dimension as Exclude<LearnerProfile[keyof LearnerProfile], string | undefined>;
          if (!safeDimension || typeof safeDimension !== "object" || !("value" in safeDimension)) {
            return null;
          }

          return (
            <LearnerProfileDimensionCard
              key={key}
              label={DIMENSION_LABELS[key] ?? key}
              dimension={safeDimension}
            />
          );
        })}
      </div>

      <ProfileChangeCompare history={history} />

      <div className={styles.historyShell}>
        <p className={styles.historyTitle}>更新历史</p>
        <ProfileHistoryList history={history} />
      </div>

      <AssessmentPanel assessment={assessment} />

      {onSubmitFeedback ? (
        <ResourceFeedbackForm runId={runId} onSubmit={onSubmitFeedback} />
      ) : null}
    </section>
  );
}
