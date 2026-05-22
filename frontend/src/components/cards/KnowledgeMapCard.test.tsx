import "@testing-library/jest-dom/vitest";
import { fireEvent, render, screen } from "@testing-library/react";
import { useState } from "react";
import { describe, expect, it } from "vitest";

import { KnowledgeMapCard } from "@/src/components/cards/KnowledgeMapCard";
import { KnowledgeMapGraph } from "@/src/components/cards/KnowledgeMapGraph";
import { buildKnowledgeMapLayout } from "@/src/lib/knowledge-map";
import type { ResourceCard } from "@/src/lib/types";

const layout = buildKnowledgeMapLayout({
  body_type: "knowledge_map_body",
  map_title: "Traversal map",
  map_mode: "concept_graph",
  nodes: [
    { id: "tree-basic", label: "Tree Structure", kind: "concept" },
    { id: "tree-preorder", label: "Preorder Traversal", kind: "method" },
    { id: "graph-repr", label: "Graph Representation", kind: "concept" },
  ],
  edges: [{ from: "tree-basic", to: "tree-preorder", label: "traversed by" }],
  focus_nodes: ["tree-basic"],
  reading_hint: "Start from the structure.",
});

describe("KnowledgeMapGraph", () => {
  it("renders the graph shell and reading hint before selection", () => {
    render(<KnowledgeMapGraph layout={layout} readingHint="Start from the structure." />);

    expect(screen.getByRole("img", { name: /knowledge map graph/i })).toBeInTheDocument();
    expect(screen.getByText(/reading hint/i)).toBeInTheDocument();
    expect(screen.getByText(/start from the structure\./i)).toBeInTheDocument();
    expect(screen.getByText(/^Tree$/)).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /tree structure/i })).toBeInTheDocument();
    expect(screen.queryByText(/^traversed by$/i)).not.toBeInTheDocument();
  });

  it("shows the selected node details after click", () => {
    const { container } = render(
      <KnowledgeMapGraph layout={layout} readingHint="Start from the structure." />,
    );

    const selectedNodeButton = screen.getByRole("button", { name: /tree structure/i });

    fireEvent.click(selectedNodeButton);

    expect(screen.getByText(/selected node/i)).toBeInTheDocument();
    expect(screen.getByRole("heading", { name: /tree structure/i })).toBeInTheDocument();
    expect(screen.getByRole("listitem")).toHaveTextContent(
      /tree structure\s*->\s*preorder traversal\s*\(traversed by\)/i,
    );
    expect(selectedNodeButton).toHaveAttribute("data-selected", "true");
    expect(container.querySelector('[data-edge-id="tree-basic::tree-preorder"]')).toHaveAttribute(
      "data-edge-selected",
      "true",
    );
  });

  it("marks focus nodes visually", () => {
    render(<KnowledgeMapGraph layout={layout} readingHint="Start from the structure." />);

    expect(screen.getByRole("button", { name: /tree structure/i })).toHaveAttribute("data-focus", "true");
  });

  it("keeps selection visible while a different node is hovered", () => {
    const { container } = render(
      <KnowledgeMapGraph layout={layout} readingHint="Start from the structure." />,
    );

    const selectedNodeButton = screen.getByRole("button", { name: /tree structure/i });
    const hoveredNodeButton = screen.getByRole("button", { name: /graph representation/i });

    fireEvent.click(selectedNodeButton);
    fireEvent.mouseEnter(hoveredNodeButton);

    expect(selectedNodeButton).toHaveAttribute("data-selected", "true");
    expect(selectedNodeButton).toHaveAttribute("data-hovered", "false");
    expect(hoveredNodeButton).toHaveAttribute("data-hovered", "true");
    expect(hoveredNodeButton).toHaveAttribute("data-selected", "false");
    expect(container.querySelector('[data-edge-id="tree-basic::tree-preorder"]')).toHaveAttribute(
      "data-edge-selected",
      "true",
    );
    expect(container.querySelector('[data-edge-id="tree-basic::tree-preorder"]')).toHaveAttribute(
      "data-edge-hovered",
      "false",
    );
    expect(screen.getByRole("heading", { name: /tree structure/i })).toBeInTheDocument();
  });

  it("shows the related edge label only when a node is active", () => {
    render(<KnowledgeMapGraph layout={layout} readingHint="Start from the structure." />);

    expect(screen.queryByText(/^traversed by$/i)).not.toBeInTheDocument();

    fireEvent.mouseEnter(screen.getByRole("button", { name: /tree structure/i }));

    expect(screen.getByText(/^traversed by$/i)).toBeInTheDocument();
  });

  it("supports controlled selection while keeping the same interaction surface", () => {
    function ControlledHarness() {
      const [selectedNodeId, setSelectedNodeId] = useState<string | null>("graph-repr");

      return (
        <KnowledgeMapGraph
          layout={layout}
          onSelectedNodeChange={setSelectedNodeId}
          readingHint="Start from the structure."
          selectedNodeId={selectedNodeId}
        />
      );
    }

    render(<ControlledHarness />);

    const controlledSelectedButton = screen.getByRole("button", {
      name: /graph representation/i,
    });
    const controlledNextButton = screen.getByRole("button", {
      name: /tree structure/i,
    });

    expect(controlledSelectedButton).toHaveAttribute("data-selected", "true");

    fireEvent.click(controlledNextButton);

    expect(controlledNextButton).toHaveAttribute("data-selected", "true");
    expect(screen.getByRole("heading", { name: /tree structure/i })).toBeInTheDocument();
  });

  it("uses a distinct marker id per rendered graph instance", () => {
    const { container } = render(
      <>
        <KnowledgeMapGraph layout={layout} readingHint="Start from the structure." />
        <KnowledgeMapGraph layout={layout} readingHint="Start from the structure." />
      </>,
    );

    const markerIds = Array.from(container.querySelectorAll("marker")).map((marker) =>
      marker.getAttribute("id"),
    );
    const markerEndValues = Array.from(container.querySelectorAll("path[marker-end]")).map((path) =>
      path.getAttribute("marker-end"),
    );
    const markerEndCounts = markerEndValues.reduce<Record<string, number>>((counts, markerEndValue) => {
      if (!markerEndValue) {
        return counts;
      }
      counts[markerEndValue] = (counts[markerEndValue] ?? 0) + 1;
      return counts;
    }, {});

    expect(markerIds).toHaveLength(2);
    expect(new Set(markerIds).size).toBe(2);
    expect(markerEndCounts[`url(#${markerIds[0]})`]).toBe(1);
    expect(markerEndCounts[`url(#${markerIds[1]})`]).toBe(1);
  });
});

function createKnowledgeMapCard(
  body: ResourceCard["body"],
  overrides: Partial<ResourceCard> = {},
): ResourceCard {
  return {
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
    body,
    ...overrides,
  };
}

describe("KnowledgeMapCard", () => {
  it("renders graph-first for valid knowledge map bodies with nodes", () => {
    render(
      <KnowledgeMapCard
        card={createKnowledgeMapCard({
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
        })}
      />,
    );

    expect(screen.getByRole("img", { name: /knowledge map graph/i })).toBeInTheDocument();
    expect(screen.getByText(/^Reading hint$/)).toBeInTheDocument();
    expect(screen.queryByText(/^Hint:/i)).not.toBeInTheDocument();
    expect(screen.getByRole("button", { name: /tree structure/i })).toBeInTheDocument();
  });

  it("falls back to textual rendering when the body is not graph-safe", () => {
    render(
      <KnowledgeMapCard
        card={createKnowledgeMapCard({
          body_type: "knowledge_map_body",
          map_title: "Broken graph",
        } as ResourceCard["body"])}
      />,
    );

    expect(screen.getByText(/broken graph/i)).toBeInTheDocument();
    expect(screen.queryByText(/^Reading hint$/)).not.toBeInTheDocument();
    expect(screen.queryByRole("img", { name: /knowledge map graph/i })).not.toBeInTheDocument();
  });

  it("falls back to textual rendering when graph data has no nodes", () => {
    render(
      <KnowledgeMapCard
        card={createKnowledgeMapCard({
          body_type: "knowledge_map_body",
          map_title: "Empty graph",
          map_mode: "concept_graph",
          nodes: [],
          edges: [],
          focus_nodes: [],
          reading_hint: "Nothing to render yet.",
        })}
      />,
    );

    expect(screen.getByText(/empty graph/i)).toBeInTheDocument();
    expect(screen.getByText(/hint: nothing to render yet\./i)).toBeInTheDocument();
    expect(screen.queryByText(/^Reading hint$/)).not.toBeInTheDocument();
    expect(screen.queryByRole("img", { name: /knowledge map graph/i })).not.toBeInTheDocument();
  });
});
