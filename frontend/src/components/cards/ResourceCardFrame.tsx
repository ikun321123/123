import type { ReactNode } from "react";

import type { ResourceCard } from "@/src/lib/types";
import styles from "@/src/components/workspace/learning-workspace.module.css";

interface ResourceCardFrameProps {
  card: ResourceCard;
  children: ReactNode;
}

export function ResourceCardFrame({ card, children }: ResourceCardFrameProps) {
  return (
    <article className={styles.cardFrame}>
      <div className={styles.cardHeader}>
        <div>
          <p className={styles.cardEyebrow}>{card.card_type}</p>
          <h4 className={styles.cardTitle}>{card.title}</h4>
          {card.subtitle ? <p className={styles.cardSubtitle}>{card.subtitle}</p> : null}
        </div>
        <span className={styles.badge}>{card.status}</span>
      </div>

      <div className={styles.tagRow}>
        {card.summary_tags.map((tag) => (
          <span className={styles.tag} key={tag}>
            {tag}
          </span>
        ))}
      </div>

      <div className={styles.cardBody}>{children}</div>

      <div className={styles.citationBox}>
        <strong>Evidence summary</strong>
        <ul>
          {card.citations.map((citation) => (
            <li key={citation.unit_id}>
              {citation.label}: {citation.reason}
            </li>
          ))}
        </ul>
      </div>
    </article>
  );
}
