# Knowledge Map Graph Rendering Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Replace the current text-list rendering for `knowledge_map` cards with a zero-dependency SVG concept graph that supports focus highlighting, hover emphasis, click-to-inspect details, and graceful fallback.

**Architecture:** Keep the card shell in the existing card layer, move graph normalization and layout into a pure TypeScript utility module, and render the final visualization through a dedicated SVG component. Interaction state stays local to the knowledge-map card; no workspace-global state or new external graph libraries are introduced.

**Tech Stack:** Next.js 15, React 19, TypeScript, CSS Modules, native SVG, existing frontend card/workspace architecture.

---

## Implementation Rules

- No new visualization dependency may be added.
- The knowledge map graph must render from the backend `knowledge_map_body` shape already produced by the API.
- Introduce typed frontend models for `knowledge_map_body`; do not keep relying on `Record<string, unknown>` plus inline casts.
- Layout must be deterministic and rule-based, not force-directed.
- Topic clustering must prefer semantic grouping by id prefix such as `tree`, `graph`, and `sorting`, with an `other` fallback cluster.
- Mobile behavior must prefer horizontal scroll and stable readability over aggressive auto-shrinking.
- The selected-node detail panel must live inside the card below the SVG, not in the workspace sidebar.
- If graph rendering cannot proceed because the data is incomplete, the card must fall back to the current textual representation instead of showing a blank card.
- Tests should focus on pure normalization/layout functions first, with only a small amount of component behavior coverage.

---

## File Structure

### New frontend files

- `frontend/src/lib/knowledge-map.ts`
  Pure graph parsing, topic clustering, deterministic layout, and SVG edge-path helpers.
- `frontend/src/components/cards/KnowledgeMapGraph.tsx`
  Pure SVG renderer plus local interaction state inputs.
- `frontend/src/components/cards/knowledge-map-graph.module.css`
  SVG graph, detail panel, legend, and responsive overflow styling.

### Existing frontend files to modify

- `frontend/src/lib/types.ts`
  Add typed knowledge-map body models and helper-safe exports.
- `frontend/src/components/cards/KnowledgeMapCard.tsx`
  Replace inline list rendering with typed parse, fallback logic, and graph composition.
- `frontend/src/components/workspace/learning-workspace.module.css`
  Remove or de-emphasize old `mapList`/`mapNode`/`mapEdges` assumptions if no longer primary.

### New frontend test files

- `frontend/src/lib/knowledge-map.test.ts`
  Pure-function coverage for parsing, grouping, layout ordering, and path generation.
- `frontend/src/components/cards/KnowledgeMapCard.test.tsx`
  Behavioral coverage for fallback mode, focus highlighting hooks, and selected-node detail rendering.

---

## Task 1: Add Typed Knowledge Map Models

**Files:**
- Modify: `frontend/src/lib/types.ts`
- Test: `frontend/src/lib/knowledge-map.test.ts`

- [ ] **Step 1: Write the failing type-oriented test cases for knowledge-map parsing**

Create `frontend/src/lib/knowledge-map.test.ts` with tests that expect a typed parser API:

```ts
import { describe, expect, it } from "vitest";

import {
  getKnowledgeMapBody,
  isKnowledgeMapBody,
} from "@/src/lib/knowledge-map";

describe("knowledge map body typing", () => {
  it("recognizes a valid knowledge map body", () => {
    const body = {
      body_type: "knowledge_map_body",
      map_title: "Traversal relationships",
      map_mode: "concept_graph",
      nodes: [{ id: "tree-basic", label: "Tree Structure", kind: "concept" }],
      edges: [],
      focus_nodes: ["tree-basic"],
      reading_hint: "Follow the structure first.",
    };

    expect(isKnowledgeMapBody(body)).toBe(true);
    expect(getKnowledgeMapBody(body)?.map_title).toBe("Traversal relationships");
  });

  it("rejects bodies missing required graph arrays", () => {
    expect(
      isKnowledgeMapBody({
        body_type: "knowledge_map_body",
        map_title: "Broken graph",
      }),
    ).toBe(false);
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `npm test -- --run frontend/src/lib/knowledge-map.test.ts`
Expected: FAIL because `knowledge-map.ts` helpers do not exist yet.

- [ ] **Step 3: Add typed models to `types.ts`**

Modify `frontend/src/lib/types.ts` to add:

```ts
export interface KnowledgeMapNode {
  id: string;
  label: string;
  kind: string;
}

export interface KnowledgeMapEdge {
  from: string;
  to: string;
  label?: string;
}

export interface KnowledgeMapBody {
  body_type: "knowledge_map_body";
  map_title: string;
  map_mode: string;
  nodes: KnowledgeMapNode[];
  edges: KnowledgeMapEdge[];
  focus_nodes: string[];
  reading_hint: string;
}
```

- [ ] **Step 4: Run test to verify the type exports alone are not enough yet**

Run: `npm test -- --run frontend/src/lib/knowledge-map.test.ts`
Expected: FAIL because parser helpers still do not exist.

- [ ] **Step 5: Commit**

```bash
git add frontend/src/lib/types.ts frontend/src/lib/knowledge-map.test.ts
git commit -m "test: define typed knowledge map frontend models"
```

---

## Task 2: Build Pure Knowledge Map Parsing and Layout Utilities

**Files:**
- Create: `frontend/src/lib/knowledge-map.ts`
- Test: `frontend/src/lib/knowledge-map.test.ts`

- [ ] **Step 1: Extend the failing test file with layout and grouping expectations**

Append these tests to `frontend/src/lib/knowledge-map.test.ts`:

```ts
import {
  buildKnowledgeMapLayout,
  clusterNodesByTopic,
  getKnowledgeMapBody,
} from "@/src/lib/knowledge-map";

describe("knowledge map layout", () => {
  const body = getKnowledgeMapBody({
    body_type: "knowledge_map_body",
    map_title: "Traversal and search",
    map_mode: "concept_graph",
    nodes: [
      { id: "tree-basic", label: "Tree Structure", kind: "concept" },
      { id: "tree-preorder", label: "Preorder Traversal", kind: "method" },
      { id: "graph-repr", label: "Graph Representation", kind: "concept" },
      { id: "graph-bfs", label: "Graph BFS", kind: "method" },
    ],
    edges: [
      { from: "tree-basic", to: "tree-preorder", label: "traversed by" },
      { from: "graph-repr", to: "graph-bfs", label: "enables" },
    ],
    focus_nodes: ["tree-basic", "graph-repr"],
    reading_hint: "Start from structures.",
  })!;

  it("clusters nodes by semantic topic prefix", () => {
    const clusters = clusterNodesByTopic(body.nodes);

    expect(clusters.map((cluster) => cluster.key)).toEqual(["tree", "graph"]);
  });

  it("places concept nodes before method nodes inside each cluster", () => {
    const layout = buildKnowledgeMapLayout(body);
    const treeNodes = layout.clusters.find((cluster) => cluster.key === "tree")!.nodes;

    expect(treeNodes.map((node) => node.id)).toEqual(["tree-basic", "tree-preorder"]);
  });

  it("returns stable positioned nodes and edge paths", () => {
    const layout = buildKnowledgeMapLayout(body);

    expect(layout.nodesById["tree-basic"].x).toBeGreaterThanOrEqual(0);
    expect(layout.nodesById["graph-bfs"].y).toBeGreaterThan(layout.nodesById["graph-repr"].y);
    expect(layout.edges[0].path.startsWith("M")).toBe(true);
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `npm test -- --run frontend/src/lib/knowledge-map.test.ts`
Expected: FAIL because utility functions do not exist.

- [ ] **Step 3: Implement `knowledge-map.ts` with parsing, grouping, and deterministic layout**

Create `frontend/src/lib/knowledge-map.ts`:

```ts
import type {
  KnowledgeMapBody,
  KnowledgeMapEdge,
  KnowledgeMapNode,
} from "@/src/lib/types";

interface TopicCluster {
  key: string;
  label: string;
  nodes: KnowledgeMapNode[];
}

interface PositionedNode extends KnowledgeMapNode {
  topic: string;
  x: number;
  y: number;
  width: number;
  height: number;
  isFocus: boolean;
}

interface PositionedEdge extends KnowledgeMapEdge {
  path: string;
}

export interface KnowledgeMapLayout {
  width: number;
  height: number;
  clusters: Array<{ key: string; label: string; nodes: PositionedNode[] }>;
  nodesById: Record<string, PositionedNode>;
  edges: PositionedEdge[];
}

const NODE_WIDTH = 176;
const NODE_HEIGHT = 72;
const CLUSTER_GAP = 56;
const NODE_GAP = 20;
const PADDING_X = 28;
const PADDING_Y = 28;

function inferTopicKey(nodeId: string): string {
  if (nodeId.startsWith("tree-")) return "tree";
  if (nodeId.startsWith("graph-")) return "graph";
  if (nodeId.startsWith("sorting-") || nodeId.startsWith("sort-") || nodeId.startsWith("merge-") || nodeId.startsWith("quick-")) {
    return "sorting";
  }
  return "other";
}

function topicLabel(topic: string): string {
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

function kindOrder(kind: string): number {
  return kind === "concept" ? 0 : 1;
}

export function isKnowledgeMapBody(value: unknown): value is KnowledgeMapBody {
  if (!value || typeof value !== "object") return false;
  const body = value as Partial<KnowledgeMapBody>;
  return (
    body.body_type === "knowledge_map_body" &&
    typeof body.map_title === "string" &&
    typeof body.map_mode === "string" &&
    Array.isArray(body.nodes) &&
    Array.isArray(body.edges) &&
    Array.isArray(body.focus_nodes) &&
    typeof body.reading_hint === "string"
  );
}

export function getKnowledgeMapBody(value: unknown): KnowledgeMapBody | null {
  return isKnowledgeMapBody(value) ? value : null;
}

export function clusterNodesByTopic(nodes: KnowledgeMapNode[]): TopicCluster[] {
  const groups = new Map<string, KnowledgeMapNode[]>();

  for (const node of nodes) {
    const key = inferTopicKey(node.id);
    const current = groups.get(key) ?? [];
    current.push(node);
    groups.set(key, current);
  }

  return [...groups.entries()]
    .sort(([left], [right]) => left.localeCompare(right))
    .map(([key, groupedNodes]) => ({
      key,
      label: topicLabel(key),
      nodes: [...groupedNodes].sort((left, right) => {
        const kindDelta = kindOrder(left.kind) - kindOrder(right.kind);
        return kindDelta !== 0 ? kindDelta : left.label.localeCompare(right.label);
      }),
    }));
}

function buildEdgePath(source: PositionedNode, target: PositionedNode): string {
  const startX = source.x + source.width;
  const startY = source.y + source.height / 2;
  const endX = target.x;
  const endY = target.y + target.height / 2;
  const delta = Math.max(24, Math.abs(endX - startX) / 2);

  return `M ${startX} ${startY} C ${startX + delta} ${startY}, ${endX - delta} ${endY}, ${endX} ${endY}`;
}

export function buildKnowledgeMapLayout(body: KnowledgeMapBody): KnowledgeMapLayout {
  const clusters = clusterNodesByTopic(body.nodes);
  const nodesById: Record<string, PositionedNode> = {};
  let currentX = PADDING_X;
  let maxHeight = 0;

  const positionedClusters = clusters.map((cluster) => {
    const positionedNodes = cluster.nodes.map((node, index) => {
      const positioned: PositionedNode = {
        ...node,
        topic: cluster.key,
        x: currentX,
        y: PADDING_Y + index * (NODE_HEIGHT + NODE_GAP),
        width: NODE_WIDTH,
        height: NODE_HEIGHT,
        isFocus: body.focus_nodes.includes(node.id),
      };
      nodesById[node.id] = positioned;
      return positioned;
    });

    const clusterHeight =
      positionedNodes.length > 0
        ? positionedNodes[positionedNodes.length - 1].y + NODE_HEIGHT + PADDING_Y
        : PADDING_Y * 2;

    maxHeight = Math.max(maxHeight, clusterHeight);
    currentX += NODE_WIDTH + CLUSTER_GAP;

    return {
      key: cluster.key,
      label: cluster.label,
      nodes: positionedNodes,
    };
  });

  const edges: PositionedEdge[] = body.edges
    .filter((edge) => nodesById[edge.from] && nodesById[edge.to])
    .map((edge) => ({
      ...edge,
      path: buildEdgePath(nodesById[edge.from], nodesById[edge.to]),
    }));

  return {
    width: Math.max(currentX - CLUSTER_GAP + PADDING_X, 320),
    height: Math.max(maxHeight, 220),
    clusters: positionedClusters,
    nodesById,
    edges,
  };
}
```

- [ ] **Step 4: Run test to verify it passes**

Run: `npm test -- --run frontend/src/lib/knowledge-map.test.ts`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add frontend/src/lib/knowledge-map.ts frontend/src/lib/knowledge-map.test.ts
git commit -m "feat: add deterministic knowledge map layout utilities"
```

---

## Task 3: Add a Dedicated SVG Graph Renderer

**Files:**
- Create: `frontend/src/components/cards/KnowledgeMapGraph.tsx`
- Create: `frontend/src/components/cards/knowledge-map-graph.module.css`
- Test: `frontend/src/components/cards/KnowledgeMapCard.test.tsx`

- [ ] **Step 1: Write the failing component behavior tests**

Create `frontend/src/components/cards/KnowledgeMapCard.test.tsx`:

```tsx
import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { KnowledgeMapGraph } from "@/src/components/cards/KnowledgeMapGraph";
import { buildKnowledgeMapLayout } from "@/src/lib/knowledge-map";

const layout = buildKnowledgeMapLayout({
  body_type: "knowledge_map_body",
  map_title: "Traversal map",
  map_mode: "concept_graph",
  nodes: [
    { id: "tree-basic", label: "Tree Structure", kind: "concept" },
    { id: "tree-preorder", label: "Preorder Traversal", kind: "method" },
  ],
  edges: [{ from: "tree-basic", to: "tree-preorder", label: "traversed by" }],
  focus_nodes: ["tree-basic"],
  reading_hint: "Start from the structure.",
});

describe("KnowledgeMapGraph", () => {
  it("shows the selected node details after click", () => {
    render(<KnowledgeMapGraph layout={layout} readingHint="Start from the structure." />);

    fireEvent.click(screen.getByRole("button", { name: /tree structure/i }));

    expect(screen.getByText(/selected node/i)).toBeInTheDocument();
    expect(screen.getByText(/tree structure/i)).toBeInTheDocument();
    expect(screen.getByText(/traversed by/i)).toBeInTheDocument();
  });

  it("marks focus nodes visually", () => {
    render(<KnowledgeMapGraph layout={layout} readingHint="Start from the structure." />);

    expect(screen.getByRole("button", { name: /tree structure/i })).toHaveAttribute("data-focus", "true");
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `npm test -- --run frontend/src/components/cards/KnowledgeMapCard.test.tsx`
Expected: FAIL because the component does not exist.

- [ ] **Step 3: Implement the SVG graph renderer and styles**

Create `frontend/src/components/cards/KnowledgeMapGraph.tsx`:

```tsx
"use client";

import { useMemo, useState } from "react";

import type { KnowledgeMapLayout } from "@/src/lib/knowledge-map";
import styles from "./knowledge-map-graph.module.css";

interface KnowledgeMapGraphProps {
  layout: KnowledgeMapLayout;
  readingHint: string;
}

export function KnowledgeMapGraph({ layout, readingHint }: KnowledgeMapGraphProps) {
  const [selectedNodeId, setSelectedNodeId] = useState<string | null>(null);
  const [hoveredNodeId, setHoveredNodeId] = useState<string | null>(null);

  const activeNodeId = hoveredNodeId ?? selectedNodeId;
  const relatedEdges = useMemo(
    () =>
      activeNodeId
        ? layout.edges.filter((edge) => edge.from === activeNodeId || edge.to === activeNodeId)
        : [],
    [activeNodeId, layout.edges],
  );

  const selectedNode = selectedNodeId ? layout.nodesById[selectedNodeId] : null;

  return (
    <div className={styles.graphShell}>
      <div className={styles.graphScroller}>
        <svg
          className={styles.graphCanvas}
          viewBox={`0 0 ${layout.width} ${layout.height}`}
          role="img"
          aria-label="Knowledge map graph"
        >
          <defs>
            <marker id="knowledge-map-arrow" markerWidth="10" markerHeight="10" refX="8" refY="5" orient="auto">
              <path d="M 0 0 L 10 5 L 0 10 z" className={styles.arrowHead} />
            </marker>
          </defs>

          {layout.clusters.map((cluster) => (
            <g key={cluster.key}>
              <text className={styles.clusterLabel} x={cluster.nodes[0]?.x ?? 0} y={20}>
                {cluster.label}
              </text>
            </g>
          ))}

          {layout.edges.map((edge, index) => {
            const isActive = activeNodeId ? edge.from === activeNodeId || edge.to === activeNodeId : false;

            return (
              <g key={`${edge.from}-${edge.to}-${index}`}>
                <path
                  d={edge.path}
                  className={isActive ? styles.edgeActive : styles.edge}
                  markerEnd="url(#knowledge-map-arrow)"
                />
                {isActive && edge.label ? (
                  <text className={styles.edgeLabel}>
                    <textPath href={`#edge-path-${index}`} startOffset="50%">
                      {edge.label}
                    </textPath>
                  </text>
                ) : null}
              </g>
            );
          })}

          {layout.edges.map((edge, index) => (
            <path d={edge.path} id={`edge-path-${index}`} key={`path-def-${index}`} className={styles.edgePathDef} />
          ))}

          {Object.values(layout.nodesById).map((node) => {
            const isActive = activeNodeId === node.id;

            return (
              <foreignObject key={node.id} x={node.x} y={node.y} width={node.width} height={node.height}>
                <button
                  aria-label={node.label}
                  className={isActive ? styles.nodeButtonActive : styles.nodeButton}
                  data-focus={node.isFocus ? "true" : "false"}
                  data-kind={node.kind}
                  onClick={() => setSelectedNodeId(node.id)}
                  onMouseEnter={() => setHoveredNodeId(node.id)}
                  onMouseLeave={() => setHoveredNodeId((current) => (current === node.id ? null : current))}
                  type="button"
                >
                  <strong>{node.label}</strong>
                  <span>{node.kind}</span>
                </button>
              </foreignObject>
            );
          })}
        </svg>
      </div>

      <div className={styles.detailPanel}>
        {selectedNode ? (
          <>
            <p className={styles.detailEyebrow}>Selected node</p>
            <h4 className={styles.detailTitle}>{selectedNode.label}</h4>
            <p className={styles.detailMeta}>
              {selectedNode.kind} · {selectedNode.isFocus ? "focus node" : selectedNode.topic}
            </p>
            <ul className={styles.detailList}>
              {relatedEdges.map((edge, index) => (
                <li key={`${edge.from}-${edge.to}-${index}`}>
                  {edge.from} → {edge.to}
                  {edge.label ? ` (${edge.label})` : ""}
                </li>
              ))}
            </ul>
          </>
        ) : (
          <>
            <p className={styles.detailEyebrow}>Reading hint</p>
            <p className={styles.detailHint}>{readingHint}</p>
          </>
        )}
      </div>
    </div>
  );
}
```

Create `frontend/src/components/cards/knowledge-map-graph.module.css`:

```css
.graphShell {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.graphScroller {
  overflow-x: auto;
  padding-bottom: 4px;
}

.graphCanvas {
  width: 100%;
  min-width: 640px;
  height: auto;
}

.clusterLabel {
  fill: var(--color-muted);
  font-size: 12px;
  font-weight: 700;
  letter-spacing: 0.08em;
  text-transform: uppercase;
}

.edge,
.edgeActive,
.edgePathDef {
  fill: none;
}

.edge {
  stroke: #c7ced8;
  stroke-width: 2;
}

.edgeActive {
  stroke: #1d4ed8;
  stroke-width: 3;
}

.edgePathDef {
  stroke: transparent;
}

.arrowHead {
  fill: currentColor;
  color: #94a3b8;
}

.edgeLabel {
  fill: var(--color-muted);
  font-size: 11px;
  text-anchor: middle;
}

.nodeButton,
.nodeButtonActive {
  width: 100%;
  height: 100%;
  border-radius: 18px;
  border: 1px solid #d5dbe3;
  background: #f8fafc;
  color: var(--color-ink);
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  justify-content: space-between;
  padding: 12px;
  font: inherit;
  text-align: left;
}

.nodeButton[data-kind="concept"] {
  background: #edf4ff;
}

.nodeButton[data-kind="method"] {
  background: #fff6e8;
}

.nodeButton[data-focus="true"] {
  border-color: #2563eb;
  box-shadow: 0 0 0 2px rgba(37, 99, 235, 0.12);
}

.nodeButtonActive {
  composes: nodeButton;
  border-color: #1d4ed8;
  box-shadow: 0 10px 24px rgba(37, 99, 235, 0.18);
  transform: translateY(-1px);
}

.detailPanel {
  border: 1px solid var(--color-hairline);
  border-radius: 18px;
  background: #fcfcfd;
  padding: 16px;
}

.detailEyebrow,
.detailMeta,
.detailHint,
.detailList {
  margin: 0;
}

.detailEyebrow {
  color: var(--color-primary);
  font-size: 12px;
  font-weight: 700;
  text-transform: uppercase;
}

.detailTitle {
  margin: 8px 0 4px;
  font-size: 20px;
}

.detailMeta {
  color: var(--color-muted);
}

.detailHint {
  color: var(--color-body);
  line-height: 1.6;
}

.detailList {
  margin-top: 12px;
  padding-left: 18px;
  color: var(--color-body);
}

@media (max-width: 720px) {
  .graphCanvas {
    min-width: 720px;
  }
}
```

- [ ] **Step 4: Run test to verify it passes**

Run: `npm test -- --run frontend/src/components/cards/KnowledgeMapCard.test.tsx`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add frontend/src/components/cards/KnowledgeMapGraph.tsx frontend/src/components/cards/knowledge-map-graph.module.css frontend/src/components/cards/KnowledgeMapCard.test.tsx
git commit -m "feat: add svg knowledge map graph component"
```

---

## Task 4: Replace the Current Text List Card With Graph + Fallback

**Files:**
- Modify: `frontend/src/components/cards/KnowledgeMapCard.tsx`
- Test: `frontend/src/components/cards/KnowledgeMapCard.test.tsx`

- [ ] **Step 1: Extend the failing card test to cover fallback behavior**

Append to `frontend/src/components/cards/KnowledgeMapCard.test.tsx`:

```tsx
import { render, screen } from "@testing-library/react";

import { KnowledgeMapCard } from "@/src/components/cards/KnowledgeMapCard";

describe("KnowledgeMapCard fallback", () => {
  it("falls back to textual rendering when the body is not graph-safe", () => {
    render(
      <KnowledgeMapCard
        card={{
          card_id: "card_1",
          run_id: "run_1",
          stage_id: "stage_1_foundation",
          card_type: "knowledge_map",
          title: "Knowledge map",
          subtitle: "",
          status: "ready",
          priority: "secondary",
          default_expanded: false,
          retryable: true,
          error: null,
          summary_tags: [],
          citations: [],
          source_snapshot_ids: [],
          actions: [],
          body: { body_type: "knowledge_map_body", map_title: "Broken graph" },
        }}
      />,
    );

    expect(screen.getByText(/broken graph/i)).toBeInTheDocument();
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `npm test -- --run frontend/src/components/cards/KnowledgeMapCard.test.tsx`
Expected: FAIL because `KnowledgeMapCard` still renders only the old node and edge list.

- [ ] **Step 3: Implement graph-first rendering with text fallback**

Modify `frontend/src/components/cards/KnowledgeMapCard.tsx`:

```tsx
import type { KnowledgeMapBody, ResourceCard } from "@/src/lib/types";
import {
  buildKnowledgeMapLayout,
  getKnowledgeMapBody,
} from "@/src/lib/knowledge-map";
import styles from "@/src/components/workspace/learning-workspace.module.css";

import { ResourceCardFrame } from "./ResourceCardFrame";
import { KnowledgeMapGraph } from "./KnowledgeMapGraph";

interface KnowledgeMapCardProps {
  card: ResourceCard;
}

function renderFallback(body: Partial<KnowledgeMapBody>) {
  return (
    <>
      {body.map_title ? <p className={styles.lead}>{body.map_title}</p> : null}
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
          {body.edges!.map((edge, index) => (
            <p className={styles.paragraph} key={`${edge.from}-${edge.to}-${index}`}>
              {edge.from} {"->"} {edge.to}
              {edge.label ? ` (${edge.label})` : ""}
            </p>
          ))}
        </div>
      ) : null}
      {body.reading_hint ? <p className={styles.hint}>Hint: {body.reading_hint}</p> : null}
    </>
  );
}

export function KnowledgeMapCard({ card }: KnowledgeMapCardProps) {
  const body = getKnowledgeMapBody(card.body);

  if (!body || !body.nodes.length) {
    return <ResourceCardFrame card={card}>{renderFallback((card.body ?? {}) as Partial<KnowledgeMapBody>)}</ResourceCardFrame>;
  }

  const layout = buildKnowledgeMapLayout(body);

  return (
    <ResourceCardFrame card={card}>
      <KnowledgeMapGraph layout={layout} readingHint={body.reading_hint} />
    </ResourceCardFrame>
  );
}
```

- [ ] **Step 4: Run test to verify it passes**

Run: `npm test -- --run frontend/src/components/cards/KnowledgeMapCard.test.tsx`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add frontend/src/components/cards/KnowledgeMapCard.tsx frontend/src/components/cards/KnowledgeMapCard.test.tsx
git commit -m "feat: render knowledge map cards as interactive svg graphs"
```

---

## Task 5: Clean Up Workspace Styles and Preserve Responsive Behavior

**Files:**
- Modify: `frontend/src/components/workspace/learning-workspace.module.css`
- Test: `frontend/src/components/cards/KnowledgeMapCard.test.tsx`

- [ ] **Step 1: Add the failing responsive and fallback style assertions**

Extend `frontend/src/components/cards/KnowledgeMapCard.test.tsx` with a sanity test that expects the graph scroller wrapper class and the fallback list class to coexist depending on mode:

```tsx
it("renders the graph scroller for valid graph data", () => {
  render(<KnowledgeMapGraph layout={layout} readingHint="Start from the structure." />);
  expect(screen.getByRole("img", { name: /knowledge map graph/i })).toBeInTheDocument();
});
```

- [ ] **Step 2: Run test to verify it still passes before CSS cleanup**

Run: `npm test -- --run frontend/src/components/cards/KnowledgeMapCard.test.tsx`
Expected: PASS

- [ ] **Step 3: Reduce the old list styling to fallback-only support**

Modify `frontend/src/components/workspace/learning-workspace.module.css` to keep these classes for fallback only, without treating them as the primary graph display:

```css
.mapList {
  display: flex;
  flex-direction: column;
  gap: var(--space-3);
}

.mapNode {
  display: flex;
  flex-direction: column;
  gap: var(--space-1);
  border-radius: var(--radius-lg);
  background: var(--color-surface-soft);
  padding: var(--space-3);
}

.mapEdges {
  margin-top: var(--space-3);
  display: flex;
  flex-direction: column;
  gap: var(--space-2);
}
```

Keep existing `hint`, `paragraph`, and `lead` classes untouched so fallback remains readable.

- [ ] **Step 4: Run test to verify it still passes**

Run: `npm test -- --run frontend/src/components/cards/KnowledgeMapCard.test.tsx`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add frontend/src/components/workspace/learning-workspace.module.css
git commit -m "style: preserve fallback styles for knowledge map graph"
```

---

## Task 6: Add Frontend Test Runner Support If Missing

**Files:**
- Modify: `frontend/package.json`
- Test: `frontend/src/lib/knowledge-map.test.ts`
- Test: `frontend/src/components/cards/KnowledgeMapCard.test.tsx`

- [ ] **Step 1: Write down the failing test command assumption**

Run: `npm test -- --run frontend/src/lib/knowledge-map.test.ts`
Expected: FAIL if no test script is configured yet.

- [ ] **Step 2: Add minimal frontend test tooling**

Modify `frontend/package.json`:

```json
{
  "scripts": {
    "dev": "next dev",
    "build": "next build",
    "start": "next start",
    "lint": "next lint",
    "test": "vitest"
  },
  "devDependencies": {
    "@testing-library/react": "^16.0.0",
    "@testing-library/jest-dom": "^6.0.0",
    "jsdom": "^25.0.0",
    "typescript": "5.8.3",
    "vitest": "^2.0.0"
  }
}
```

Add any minimal `vitest` config only if required by the repo layout; keep it as small as possible.

- [ ] **Step 3: Run both knowledge-map test files**

Run: `npm test -- --run src/lib/knowledge-map.test.ts src/components/cards/KnowledgeMapCard.test.tsx`
Expected: PASS

- [ ] **Step 4: Run build verification**

Run: `npm run build`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add frontend/package.json frontend/package-lock.json
git commit -m "test: add frontend test runner for knowledge map graph coverage"
```

---

## Self-Review

### Spec coverage

- Zero new graph dependencies: covered by Tasks 2-4 and explicit rules.
- Typed body parsing: covered by Task 1.
- Deterministic layout: covered by Task 2.
- Graph renderer with focus/hover/click: covered by Task 3.
- Card-local detail panel: covered by Task 3.
- Fallback rendering: covered by Task 4.
- Responsive scroll-first mobile behavior: covered by Task 3 and Task 5.
- Pure-function-first tests: covered by Task 2 and Task 6.

### Placeholder scan

- No `TBD`, `TODO`, or “appropriate handling” placeholders remain.
- Every task has exact files and explicit commands.

### Type consistency

- `KnowledgeMapBody`, `KnowledgeMapNode`, and `KnowledgeMapEdge` are introduced once in `types.ts` and reused everywhere else.
- `buildKnowledgeMapLayout` returns a single `KnowledgeMapLayout` shape used by the SVG renderer.

## Execution Handoff

Plan complete and saved to `docs/superpowers/plans/2026-05-21-knowledge-map-graph-rendering.md`. Two execution options:

**1. Subagent-Driven (recommended)** - I dispatch a fresh subagent per task, review between tasks, fast iteration

**2. Inline Execution** - Execute tasks in this session using executing-plans, batch execution with checkpoints

Which approach?
