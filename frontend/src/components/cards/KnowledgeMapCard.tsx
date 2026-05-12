import type { ResourceCard } from "@/src/lib/types";
import styles from "@/src/components/workspace/learning-workspace.module.css";

import { ResourceCardFrame } from "./ResourceCardFrame";

interface KnowledgeMapCardProps {
  card: ResourceCard;
}

export function KnowledgeMapCard({ card }: KnowledgeMapCardProps) {
  const body = card.body as {
    nodes?: Array<{ id: string; label: string; kind: string }>;
    edges?: Array<{ from: string; to: string; label?: string }>;
    reading_hint?: string;
  };

  return (
    <ResourceCardFrame card={card}>
      <div className={styles.mapList}>
        {(body.nodes ?? []).map((node) => (
          <div className={styles.mapNode} key={node.id}>
            <strong>{node.label}</strong>
            <span>{node.kind}</span>
          </div>
        ))}
      </div>
      {(body.edges ?? []).length ? (
        <div className={styles.mapEdges}>
          {(body.edges ?? []).map((edge, index) => (
            <p className={styles.paragraph} key={`${edge.from}-${edge.to}-${index}`}>
              {edge.from} {"->"} {edge.to}
              {edge.label ? ` (${edge.label})` : ""}
            </p>
          ))}
        </div>
      ) : null}
      {body.reading_hint ? <p className={styles.hint}>Hint: {body.reading_hint}</p> : null}
    </ResourceCardFrame>
  );
}
