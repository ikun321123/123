import type { ResourceCard } from "@/src/lib/types";
import styles from "@/src/components/workspace/learning-workspace.module.css";

import { ResourceCardFrame } from "./ResourceCardFrame";

interface ConceptExplainerCardProps {
  card: ResourceCard;
}

export function ConceptExplainerCard({ card }: ConceptExplainerCardProps) {
  const body = card.body as {
    diagnosis?: {
      weak_point_summary?: string;
      why_this_happens?: string;
    };
  };

  return (
    <ResourceCardFrame card={card}>
      {body.diagnosis ? (
        <div className={styles.textBlock}>
          <p className={styles.lead}>{body.diagnosis.weak_point_summary}</p>
          <p className={styles.paragraph}>{body.diagnosis.why_this_happens}</p>
        </div>
      ) : (
        <pre className={styles.bodyPreview}>{JSON.stringify(card.body, null, 2)}</pre>
      )}
    </ResourceCardFrame>
  );
}
