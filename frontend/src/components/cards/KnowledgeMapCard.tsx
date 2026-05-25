import type { KnowledgeMapBody, ResourceCard } from "@/src/lib/types";
import { buildKnowledgeMapLayout, getKnowledgeMapBody } from "@/src/lib/knowledge-map";
import { getKnowledgeMapKindLabel } from "@/src/lib/localization";
import styles from "@/src/components/workspace/learning-workspace.module.css";

import { KnowledgeMapGraph } from "./KnowledgeMapGraph";
import { ResourceCardFrame } from "./ResourceCardFrame";

interface KnowledgeMapCardProps {
  card: ResourceCard;
}

function getFallbackBody(body: ResourceCard["body"]): Partial<KnowledgeMapBody> {
  const rawBody = typeof body === "object" && body !== null ? body : {};

  return {
    map_title: typeof rawBody.map_title === "string" ? rawBody.map_title : undefined,
    nodes: Array.isArray(rawBody.nodes) ? [] : undefined,
    edges: Array.isArray(rawBody.edges) ? [] : undefined,
    reading_hint: typeof rawBody.reading_hint === "string" ? rawBody.reading_hint : undefined,
  };
}

function renderFallback(body: Partial<KnowledgeMapBody>) {
  const hasNodes = (body.nodes?.length ?? 0) > 0;
  const hasEdges = (body.edges?.length ?? 0) > 0;

  return (
    <>
      {body.map_title ? <p className={styles.lead}>{body.map_title}</p> : null}
      {hasNodes ? (
        <div className={styles.mapList}>
          {body.nodes?.map((node) => (
            <div className={styles.mapNode} key={node.id}>
              <strong>{node.label}</strong>
              <span>{getKnowledgeMapKindLabel(node.kind)}</span>
            </div>
          ))}
        </div>
      ) : null}
      {hasEdges ? (
        <div className={styles.mapEdges}>
          {body.edges?.map((edge, index) => (
            <p className={styles.paragraph} key={`${edge.from}-${edge.to}-${index}`}>
              {edge.from} {"->"} {edge.to}
              {edge.label ? `（${edge.label}）` : ""}
            </p>
          ))}
        </div>
      ) : null}
      {body.reading_hint ? <p className={styles.hint}>提示：{body.reading_hint}</p> : null}
    </>
  );
}

export function KnowledgeMapCard({ card }: KnowledgeMapCardProps) {
  const knowledgeMapBody = getKnowledgeMapBody(card.body);

  if (!knowledgeMapBody || knowledgeMapBody.nodes.length === 0) {
    return <ResourceCardFrame card={card}>{renderFallback(getFallbackBody(card.body))}</ResourceCardFrame>;
  }

  const layout = buildKnowledgeMapLayout(knowledgeMapBody);

  return (
    <ResourceCardFrame card={card}>
      <KnowledgeMapGraph layout={layout} readingHint={knowledgeMapBody.reading_hint} />
    </ResourceCardFrame>
  );
}
