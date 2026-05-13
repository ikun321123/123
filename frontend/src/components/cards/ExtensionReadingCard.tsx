import type { ResourceCard } from "@/src/lib/types";
import styles from "@/src/components/workspace/learning-workspace.module.css";

import { ResourceCardFrame } from "./ResourceCardFrame";

interface ExtensionReadingCardProps {
  card: ResourceCard;
}

export function ExtensionReadingCard({ card }: ExtensionReadingCardProps) {
  const body = card.body as {
    reading_items?: Array<{ title?: string; why_it_matters?: string }>;
  };

  return (
    <ResourceCardFrame card={card}>
      <div className={styles.textBlock}>
        {(body.reading_items ?? []).map((item, index) => (
          <div className={styles.questionItem} key={`${card.card_id}-reading-${index}`}>
            <strong>{item.title}</strong>
            <p className={styles.paragraph}>{item.why_it_matters}</p>
          </div>
        ))}
      </div>
    </ResourceCardFrame>
  );
}
