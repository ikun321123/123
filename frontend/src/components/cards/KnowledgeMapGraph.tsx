"use client";

import { useId, useState } from "react";

import type { PositionedKnowledgeMapNode, KnowledgeMapLayout } from "@/src/lib/knowledge-map";
import { getKnowledgeMapKindLabel, getKnowledgeMapTopicLabel } from "@/src/lib/localization";

import styles from "./knowledge-map-graph.module.css";

interface KnowledgeMapGraphProps {
  layout: KnowledgeMapLayout;
  readingHint: string;
  selectedNodeId?: string | null;
  onSelectedNodeChange?: (nodeId: string | null) => void;
}

function getEdgeId(from: string, to: string): string {
  return `${from}::${to}`;
}

function getNodeCenter(node: PositionedKnowledgeMapNode) {
  return {
    x: node.x + node.width / 2,
    y: node.y + node.height / 2,
  };
}

function getNodeLabelY(node: PositionedKnowledgeMapNode) {
  return node.y + 24;
}

function getNodeKindY(node: PositionedKnowledgeMapNode) {
  return node.y + node.height - 14;
}

export function KnowledgeMapGraph({
  layout,
  readingHint,
  selectedNodeId: controlledSelectedNodeId,
  onSelectedNodeChange,
}: KnowledgeMapGraphProps) {
  const [uncontrolledSelectedNodeId, setUncontrolledSelectedNodeId] = useState<string | null>(null);
  const [hoveredNodeId, setHoveredNodeId] = useState<string | null>(null);
  const markerId = useId().replace(/:/g, "");

  const isControlled = typeof controlledSelectedNodeId !== "undefined";
  const selectedNodeId = isControlled ? controlledSelectedNodeId : uncontrolledSelectedNodeId;
  const selectedNode = selectedNodeId ? layout.nodesById[selectedNodeId] : null;
  const selectedEdges = selectedNodeId
    ? layout.edges.filter((edge) => edge.from === selectedNodeId || edge.to === selectedNodeId)
    : [];

  const handleNodeSelect = (nodeId: string) => {
    if (!isControlled) {
      setUncontrolledSelectedNodeId(nodeId);
    }

    onSelectedNodeChange?.(nodeId);
  };

  return (
    <div className={styles.graphShell}>
      <div className={styles.graphScroller}>
        <svg
          aria-label="知识图谱"
          className={styles.graphCanvas}
          role="img"
          viewBox={`0 0 ${layout.width} ${layout.height}`}
        >
          <defs>
            <marker
              id={markerId}
              markerHeight="8"
              markerWidth="8"
              orient="auto"
              refX="7"
              refY="4"
            >
              <path className={styles.arrowHead} d="M 0 0 L 8 4 L 0 8 z" />
            </marker>
          </defs>

          {layout.clusters.map((cluster) => {
            const firstNode = cluster.nodes[0];

            return (
              <text
                className={styles.clusterLabel}
                key={cluster.key}
                  x={firstNode ? firstNode.x : 0}
                  y={14}
              >
                {cluster.label}
              </text>
            );
          })}

          {layout.edges.map((edge, index) => {
            const edgeId = getEdgeId(edge.from, edge.to);
            const isHovered =
              hoveredNodeId !== null && (edge.from === hoveredNodeId || edge.to === hoveredNodeId);
            const isSelected =
              selectedNodeId !== null &&
              (edge.from === selectedNodeId || edge.to === selectedNodeId);

            return (
              <g key={`${edgeId}-${index}`}>
                <path
                  className={styles.edge}
                  d={edge.path}
                  data-edge-hovered={isHovered ? "true" : "false"}
                  data-edge-id={edgeId}
                  data-edge-selected={isSelected ? "true" : "false"}
                  markerEnd={`url(#${markerId})`}
                />
                {edge.label && (isHovered || isSelected) ? (
                  <text
                    className={styles.edgeLabel}
                    data-edge-hovered={isHovered ? "true" : "false"}
                    data-edge-selected={isSelected ? "true" : "false"}
                    textAnchor="middle"
                  >
                    <textPath href={`#${markerId}-${edgeId}-path`} startOffset="50%">
                      {edge.label}
                    </textPath>
                  </text>
                ) : null}
                <path
                  className={styles.edgePathDef}
                  d={edge.path}
                  id={`${markerId}-${edgeId}-path`}
                />
              </g>
            );
          })}

          {Object.values(layout.nodesById).map((node) => {
            const center = getNodeCenter(node);
            const isHovered = hoveredNodeId === node.id;
            const isSelected = selectedNodeId === node.id;

            return (
              <g
                aria-label={node.label}
                className={styles.nodeGroup}
                data-focus={node.isFocus ? "true" : "false"}
                data-hovered={isHovered ? "true" : "false"}
                data-kind={node.kind}
                data-selected={isSelected ? "true" : "false"}
                key={node.id}
                onClick={() => handleNodeSelect(node.id)}
                onKeyDown={(event) => {
                  if (event.key === "Enter" || event.key === " ") {
                    event.preventDefault();
                    handleNodeSelect(node.id);
                  }
                }}
                onMouseEnter={() => setHoveredNodeId(node.id)}
                onMouseLeave={() =>
                  setHoveredNodeId((currentNodeId) =>
                    currentNodeId === node.id ? null : currentNodeId,
                  )
                }
                role="button"
                tabIndex={0}
              >
                <rect
                  className={styles.nodeSurface}
                  height={node.height}
                  rx="18"
                  ry="18"
                  width={node.width}
                  x={node.x}
                  y={node.y}
                />
                <text className={styles.nodeTitle} textAnchor="middle" x={center.x} y={getNodeLabelY(node)}>
                  {node.label}
                </text>
                <text className={styles.nodeMeta} textAnchor="middle" x={center.x} y={getNodeKindY(node)}>
                  {getKnowledgeMapKindLabel(node.kind)}
                </text>
                <title>{node.label}</title>
              </g>
            );
          })}
        </svg>
      </div>

      <section className={styles.detailPanel}>
        {selectedNode ? (
          <>
            <p className={styles.detailEyebrow}>当前节点</p>
            <h3 className={styles.detailTitle}>{selectedNode.label}</h3>
            <p className={styles.detailMeta}>
              {getKnowledgeMapKindLabel(selectedNode.kind)} · {getKnowledgeMapTopicLabel(selectedNode.topic)}
              {selectedNode.isFocus ? " · 当前重点" : ""}
            </p>
            {selectedEdges.length ? (
              <ul className={styles.detailList}>
                {selectedEdges.map((edge, index) => (
                  <li key={`${edge.from}-${edge.to}-${index}`}>
                    {layout.nodesById[edge.from]?.label ?? edge.from} {"->"}{" "}
                    {layout.nodesById[edge.to]?.label ?? edge.to}
                    {edge.label ? `（${edge.label}）` : ""}
                  </li>
                ))}
              </ul>
            ) : (
              <p className={styles.detailHint}>这个节点暂时没有相连关系。</p>
            )}
          </>
        ) : (
          <>
            <p className={styles.detailEyebrow}>阅读提示</p>
            <p className={styles.detailHint}>{readingHint}</p>
          </>
        )}
      </section>
    </div>
  );
}
