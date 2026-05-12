import type { ResourceCard } from "@/src/lib/types";
import styles from "@/src/components/workspace/learning-workspace.module.css";

import { ResourceCardFrame } from "./ResourceCardFrame";

interface CodeDemoCardProps {
  card: ResourceCard;
}

export function CodeDemoCard({ card }: CodeDemoCardProps) {
  const body = card.body as {
    scenario?: string;
    snippet?: string;
    implementation_focus?: string[];
    common_bug?: string;
  };

  return (
    <ResourceCardFrame card={card}>
      {body.scenario ? <p className={styles.lead}>{body.scenario}</p> : null}
      {body.snippet ? <pre className={styles.bodyPreview}>{body.snippet}</pre> : null}
      {(body.implementation_focus ?? []).length ? (
        <div className={styles.textBlock}>
          <strong>Implementation focus</strong>
          <ul className={styles.bulletList}>
            {(body.implementation_focus ?? []).map((item) => (
              <li key={item}>{item}</li>
            ))}
          </ul>
        </div>
      ) : null}
      {body.common_bug ? <p className={styles.hint}>Common bug: {body.common_bug}</p> : null}
    </ResourceCardFrame>
  );
}
