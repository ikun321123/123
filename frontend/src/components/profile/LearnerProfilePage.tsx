import type {
  AssessmentSummary,
  LearnerProfile,
  ResourceFeedbackPayload,
} from "@/src/lib/types";

import { AssessmentPanel } from "./AssessmentPanel";
import { LearnerProfileDimensionCard } from "./LearnerProfileDimensionCard";
import { ProfileHistoryList } from "./ProfileHistoryList";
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
  major_background: "Major background",
  learning_goal: "Learning goal",
  knowledge_foundation: "Knowledge foundation",
  weak_topics: "Weak topics",
  cognitive_style: "Cognitive style",
  resource_preference: "Resource preference",
  common_mistakes: "Common mistakes",
  time_budget: "Time budget",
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
          <p className={styles.eyebrow}>Learner profile</p>
          <h1 className={styles.title}>Learner Profile</h1>
          <p className={styles.meta}>Run ID: {runId}</p>
        </header>
        <div className={styles.emptyState}>
          <p className={styles.emptyTitle}>Learner profile is not available yet.</p>
          <p className={styles.emptyText}>
            Start or refresh this learning run first so the system can prepare
            the six-dimension profile snapshot.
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
          <p className={styles.eyebrow}>Dynamic learning dossier</p>
          <h1 className={styles.title}>Learner Profile</h1>
          <p className={styles.heroText}>
            A persistent profile that turns student input, tutor followups, practice
            attempts, and resource signals into the next learning adjustment.
          </p>
          <p className={styles.meta}>Run ID: {runId}</p>
        </div>
        <p className={styles.meta}>
          Last updated: {learnerProfile.last_updated_at ?? "Not available"}
        </p>
      </header>

      <div className={styles.dossierStats} aria-label="Learning dossier signals">
        <div className={styles.statTile}>
          <span>Profile dimensions</span>
          <strong>{dimensions.length}</strong>
        </div>
        <div className={styles.statTile}>
          <span>Weak topic signals</span>
          <strong>{weakTopicCount}</strong>
        </div>
        <div className={styles.statTile}>
          <span>Feedback updates</span>
          <strong>{history.length}</strong>
        </div>
        <div className={styles.statTile}>
          <span>Risk level</span>
          <strong>{assessment?.learning_risk_level ?? "pending"}</strong>
        </div>
      </div>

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

      <div className={styles.historyShell}>
        <p className={styles.historyTitle}>Update history</p>
        <ProfileHistoryList history={history} />
      </div>

      <AssessmentPanel assessment={assessment} />

      {onSubmitFeedback ? (
        <ResourceFeedbackForm runId={runId} onSubmit={onSubmitFeedback} />
      ) : null}
    </section>
  );
}
