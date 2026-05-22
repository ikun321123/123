import type {
  KnowledgeMapBody,
  KnowledgeMapEdge,
  KnowledgeMapNode,
} from "@/src/lib/types";

export type TopicKey = "tree" | "graph" | "sorting" | "other";

export interface TopicCluster {
  key: TopicKey;
  label: string;
  nodes: KnowledgeMapNode[];
}

export interface PositionedKnowledgeMapNode extends KnowledgeMapNode {
  topic: TopicKey;
  x: number;
  y: number;
  width: number;
  height: number;
  isFocus: boolean;
}

export interface PositionedKnowledgeMapEdge extends KnowledgeMapEdge {
  path: string;
}

export interface KnowledgeMapLayoutCluster {
  key: TopicKey;
  label: string;
  nodes: PositionedKnowledgeMapNode[];
}

export interface KnowledgeMapLayout {
  width: number;
  height: number;
  clusters: KnowledgeMapLayoutCluster[];
  nodesById: Record<string, PositionedKnowledgeMapNode>;
  edges: PositionedKnowledgeMapEdge[];
}

const NODE_WIDTH = 176;
const NODE_HEIGHT = 72;
const CLUSTER_GAP = 56;
const NODE_GAP = 20;
const PADDING_X = 28;
const PADDING_Y = 28;

const TOPIC_ORDER: readonly TopicKey[] = ["tree", "graph", "sorting", "other"];

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null;
}

function isKnowledgeMapNode(value: unknown): value is KnowledgeMapNode {
  if (!isRecord(value)) {
    return false;
  }

  return (
    typeof value.id === "string" &&
    typeof value.label === "string" &&
    (value.kind === "concept" || value.kind === "method")
  );
}

function isKnowledgeMapEdge(value: unknown): value is KnowledgeMapEdge {
  if (!isRecord(value)) {
    return false;
  }

  return (
    typeof value.from === "string" &&
    typeof value.to === "string" &&
    (typeof value.label === "undefined" || typeof value.label === "string")
  );
}

function isStringArray(value: unknown): value is string[] {
  return Array.isArray(value) && value.every((entry) => typeof entry === "string");
}

function compareText(left: string, right: string): number {
  if (left < right) {
    return -1;
  }

  if (left > right) {
    return 1;
  }

  return 0;
}

function hasUniqueNodeIds(nodes: KnowledgeMapNode[]): boolean {
  const ids = new Set<string>();

  for (const node of nodes) {
    if (ids.has(node.id)) {
      return false;
    }

    ids.add(node.id);
  }

  return true;
}

function hasOnlyKnownFocusNodes(nodes: KnowledgeMapNode[], focusNodes: string[]): boolean {
  const nodeIds = new Set(nodes.map((node) => node.id));
  return focusNodes.every((focusNodeId) => nodeIds.has(focusNodeId));
}

function hasOnlyResolvedEdges(nodes: KnowledgeMapNode[], edges: KnowledgeMapEdge[]): boolean {
  const nodeIds = new Set(nodes.map((node) => node.id));
  return edges.every((edge) => nodeIds.has(edge.from) && nodeIds.has(edge.to));
}

function inferTopicKey(nodeId: string): TopicKey {
  if (nodeId.startsWith("tree-")) {
    return "tree";
  }

  if (nodeId.startsWith("graph-")) {
    return "graph";
  }

  if (
    nodeId.startsWith("sorting-") ||
    nodeId.startsWith("sort-") ||
    nodeId.startsWith("merge-") ||
    nodeId.startsWith("quick-")
  ) {
    return "sorting";
  }

  return "other";
}

function getTopicLabel(topic: TopicKey): string {
  switch (topic) {
    case "tree":
      return "Tree";
    case "graph":
      return "Graph";
    case "sorting":
      return "Sorting";
    default:
      return "Other";
  }
}

function getTopicOrder(topic: TopicKey): number {
  return TOPIC_ORDER.indexOf(topic);
}

function getKindOrder(kind: KnowledgeMapNode["kind"]): number {
  return kind === "concept" ? 0 : 1;
}

function compareNodes(left: KnowledgeMapNode, right: KnowledgeMapNode): number {
  const kindDelta = getKindOrder(left.kind) - getKindOrder(right.kind);
  if (kindDelta !== 0) {
    return kindDelta;
  }

  const labelDelta = compareText(left.label, right.label);
  if (labelDelta !== 0) {
    return labelDelta;
  }

  return compareText(left.id, right.id);
}

function buildEdgePath(
  source: PositionedKnowledgeMapNode,
  target: PositionedKnowledgeMapNode,
): string {
  if (source.x === target.x) {
    const centerX = source.x + source.width / 2;
    const sourceIsAboveTarget = source.y < target.y;
    const startY = sourceIsAboveTarget ? source.y + source.height : source.y;
    const endY = sourceIsAboveTarget ? target.y : target.y + target.height;
    const deltaY = Math.max(10, Math.abs(endY - startY) / 2);

    if (sourceIsAboveTarget) {
      return `M ${centerX} ${startY} C ${centerX} ${startY + deltaY}, ${centerX} ${endY - deltaY}, ${centerX} ${endY}`;
    }

    return `M ${centerX} ${startY} C ${centerX} ${startY - deltaY}, ${centerX} ${endY + deltaY}, ${centerX} ${endY}`;
  }

  const sourceIsLeftOfTarget = source.x < target.x;
  const startX = sourceIsLeftOfTarget ? source.x + source.width : source.x;
  const startY = source.y + source.height / 2;
  const endX = sourceIsLeftOfTarget ? target.x : target.x + target.width;
  const endY = target.y + target.height / 2;
  const deltaX = Math.max(24, Math.abs(endX - startX) / 2);

  if (sourceIsLeftOfTarget) {
    return `M ${startX} ${startY} C ${startX + deltaX} ${startY}, ${endX - deltaX} ${endY}, ${endX} ${endY}`;
  }

  return `M ${startX} ${startY} C ${startX - deltaX} ${startY}, ${endX + deltaX} ${endY}, ${endX} ${endY}`;
}

export function isKnowledgeMapBody(value: unknown): value is KnowledgeMapBody {
  if (!isRecord(value)) {
    return false;
  }

  if (
    !(
    value.body_type === "knowledge_map_body" &&
    typeof value.map_title === "string" &&
    value.map_mode === "concept_graph" &&
    Array.isArray(value.nodes) &&
    value.nodes.every(isKnowledgeMapNode) &&
    Array.isArray(value.edges) &&
    value.edges.every(isKnowledgeMapEdge) &&
    isStringArray(value.focus_nodes) &&
    typeof value.reading_hint === "string"
    )
  ) {
    return false;
  }

  return (
    hasUniqueNodeIds(value.nodes) &&
    hasOnlyKnownFocusNodes(value.nodes, value.focus_nodes) &&
    hasOnlyResolvedEdges(value.nodes, value.edges)
  );
}

export function getKnowledgeMapBody(value: unknown): KnowledgeMapBody | null {
  return isKnowledgeMapBody(value) ? value : null;
}

export function clusterNodesByTopic(nodes: KnowledgeMapNode[]): TopicCluster[] {
  const groupedNodes = new Map<TopicKey, KnowledgeMapNode[]>();

  for (const node of nodes) {
    const topic = inferTopicKey(node.id);
    const bucket = groupedNodes.get(topic);
    if (bucket) {
      bucket.push(node);
      continue;
    }

    groupedNodes.set(topic, [node]);
  }

  return [...groupedNodes.entries()]
    .sort(([leftTopic], [rightTopic]) => {
      const topicDelta = getTopicOrder(leftTopic) - getTopicOrder(rightTopic);
      if (topicDelta !== 0) {
        return topicDelta;
      }

      return compareText(leftTopic, rightTopic);
    })
    .map(([topic, topicNodes]) => ({
      key: topic,
      label: getTopicLabel(topic),
      nodes: [...topicNodes].sort(compareNodes),
    }));
}

export function buildKnowledgeMapLayout(body: KnowledgeMapBody): KnowledgeMapLayout {
  const clusters = clusterNodesByTopic(body.nodes);
  const nodesById: Record<string, PositionedKnowledgeMapNode> = {};
  let currentX = PADDING_X;
  let maxBottom = 0;

  const positionedClusters = clusters.map((cluster) => {
    const positionedNodes = cluster.nodes.map((node, index) => {
      const y = PADDING_Y + index * (NODE_HEIGHT + NODE_GAP);
      const positionedNode: PositionedKnowledgeMapNode = {
        ...node,
        topic: cluster.key,
        x: currentX,
        y,
        width: NODE_WIDTH,
        height: NODE_HEIGHT,
        isFocus: body.focus_nodes.includes(node.id),
      };

      nodesById[node.id] = positionedNode;
      maxBottom = Math.max(maxBottom, y + NODE_HEIGHT);

      return positionedNode;
    });

    currentX += NODE_WIDTH + CLUSTER_GAP;

    return {
      key: cluster.key,
      label: cluster.label,
      nodes: positionedNodes,
    };
  });

  const edges = body.edges
    .filter((edge) => edge.from in nodesById && edge.to in nodesById)
    .map((edge) => ({
      ...edge,
      path: buildEdgePath(nodesById[edge.from], nodesById[edge.to]),
    }));

  const width =
    positionedClusters.length > 0
      ? currentX - CLUSTER_GAP + PADDING_X
      : NODE_WIDTH + PADDING_X * 2;
  const height =
    maxBottom > 0 ? maxBottom + PADDING_Y : NODE_HEIGHT + PADDING_Y * 2;

  return {
    width,
    height,
    clusters: positionedClusters,
    nodesById,
    edges,
  };
}
