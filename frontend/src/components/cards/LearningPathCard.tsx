import type { ResourceCard } from "@/src/lib/types";
import styles from "@/src/components/workspace/learning-workspace.module.css";

import { ResourceCardFrame } from "./ResourceCardFrame";

interface LearningPathCardProps {
  card: ResourceCard;
}

export function LearningPathCard({ card }: LearningPathCardProps) {
  const body = card.body as {
    estimated_total_time?: string;
    stages?: Array<{ stage_id: string; label: string; status: string; goal: string }>;
    first_action?: string;
    why_this_order?: string;
  };

  return (
    <ResourceCardFrame card={card}>
      <div className={styles.textBlock}>
        {body.estimated_total_time ? <p className={styles.paragraph}>Estimated time: {body.estimated_total_time}</p> : null}
        {(body.stages ?? []).map((stage) => (
          <div className={styles.stageItem} key={stage.stage_id}>
            <strong>{stage.label}</strong>
            <span>{stage.goal}</span>
            <em>{stage.status}</em>
          </div>
        ))}
        {body.first_action ? <p className={styles.paragraph}>First action: {body.first_action}</p> : null}
        {body.why_this_order ? <p className={styles.hint}>Why this order: {body.why_this_order}</p> : null}
      </div>
    </ResourceCardFrame>
  );
}
