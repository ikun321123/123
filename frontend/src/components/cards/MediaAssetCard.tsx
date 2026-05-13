import type { ResourceCard } from "@/src/lib/types";
import styles from "@/src/components/workspace/learning-workspace.module.css";

import { ResourceCardFrame } from "./ResourceCardFrame";

interface MediaAssetCardProps {
  card: ResourceCard;
}

export function MediaAssetCard({ card }: MediaAssetCardProps) {
  const body = card.body as {
    format?: string;
    scenes?: Array<{ scene?: number; visual?: string; narration?: string }>;
  };

  return (
    <ResourceCardFrame card={card}>
      <div className={styles.textBlock}>
        {body.format ? <p className={styles.paragraph}>Format: {body.format}</p> : null}
        {(body.scenes ?? []).map((scene, index) => (
          <div className={styles.questionItem} key={`${card.card_id}-scene-${index}`}>
            <strong>Scene {scene.scene}</strong>
            <p className={styles.paragraph}>{scene.visual}</p>
            <p className={styles.hint}>{scene.narration}</p>
          </div>
        ))}
      </div>
    </ResourceCardFrame>
  );
}
