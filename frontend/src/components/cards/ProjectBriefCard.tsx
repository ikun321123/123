import type { ResourceCard } from "@/src/lib/types";
import styles from "@/src/components/workspace/learning-workspace.module.css";

import { ResourceCardFrame } from "./ResourceCardFrame";

interface ProjectBriefCardProps {
  card: ResourceCard;
}

export function ProjectBriefCard({ card }: ProjectBriefCardProps) {
  const body = card.body as {
    project_title?: string;
    goal?: string;
    deliverables?: string[];
  };

  return (
    <ResourceCardFrame card={card}>
      <div className={styles.textBlock}>
        {body.project_title ? <p className={styles.lead}>{body.project_title}</p> : null}
        {body.goal ? <p className={styles.paragraph}>{body.goal}</p> : null}
        {(body.deliverables ?? []).length ? (
          <ul className={styles.bulletList}>
            {(body.deliverables ?? []).map((item) => (
              <li key={item}>{item}</li>
            ))}
          </ul>
        ) : null}
      </div>
    </ResourceCardFrame>
  );
}
