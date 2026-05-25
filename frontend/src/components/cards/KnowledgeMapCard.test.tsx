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
  map_title: "遍历关系图",
  map_mode: "concept_graph",
  nodes: [
    { id: "tree-basic", label: "树结构", kind: "concept" },
    { id: "tree-preorder", label: "先序遍历", kind: "method" },
    { id: "graph-repr", label: "图表示", kind: "concept" },
  ],
  edges: [{ from: "tree-basic", to: "tree-preorder", label: "可用于理解" }],
  focus_nodes: ["tree-basic"],
  reading_hint: "先从结构概念开始，再看遍历方法。",
});

describe("KnowledgeMapGraph", () => {
  it("renders the graph shell and reading hint before selection", () => {
    render(<KnowledgeMapGraph layout={layout} readingHint="先从结构概念开始，再看遍历方法。" />);

    expect(screen.getByRole("img", { name: "知识图谱" })).toBeInTheDocument();
    expect(screen.getByText("阅读提示")).toBeInTheDocument();
    expect(screen.getByText("先从结构概念开始，再看遍历方法。")).toBeInTheDocument();
    expect(screen.getByText("树")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "树结构" })).toBeInTheDocument();
    expect(screen.queryByText("可用于理解")).not.toBeInTheDocument();
  });

  it("shows the selected node details after click", () => {
    const { container } = render(
      <KnowledgeMapGraph layout={layout} readingHint="先从结构概念开始，再看遍历方法。" />,
    );

    const selectedNodeButton = screen.getByRole("button", { name: "树结构" });

    fireEvent.click(selectedNodeButton);

    expect(screen.getByText("当前节点")).toBeInTheDocument();
    expect(screen.getByRole("heading", { name: "树结构" })).toBeInTheDocument();
    expect(screen.getByRole("listitem")).toHaveTextContent("树结构 -> 先序遍历（可用于理解）");
    expect(selectedNodeButton).toHaveAttribute("data-selected", "true");
    expect(container.querySelector('[data-edge-id="tree-basic::tree-preorder"]')).toHaveAttribute(
      "data-edge-selected",
      "true",
    );
  });

  it("marks focus nodes visually", () => {
    render(<KnowledgeMapGraph layout={layout} readingHint="先从结构概念开始，再看遍历方法。" />);

    expect(screen.getByRole("button", { name: "树结构" })).toHaveAttribute("data-focus", "true");
  });

  it("keeps selection visible while a different node is hovered", () => {
    const { container } = render(
      <KnowledgeMapGraph layout={layout} readingHint="先从结构概念开始，再看遍历方法。" />,
    );

    const selectedNodeButton = screen.getByRole("button", { name: "树结构" });
    const hoveredNodeButton = screen.getByRole("button", { name: "图表示" });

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
    expect(screen.getByRole("heading", { name: "树结构" })).toBeInTheDocument();
  });

  it("shows the related edge label only when a node is active", () => {
    render(<KnowledgeMapGraph layout={layout} readingHint="先从结构概念开始，再看遍历方法。" />);

    expect(screen.queryByText("可用于理解")).not.toBeInTheDocument();

    fireEvent.mouseEnter(screen.getByRole("button", { name: "树结构" }));

    expect(screen.getByText("可用于理解")).toBeInTheDocument();
  });

  it("supports controlled selection while keeping the same interaction surface", () => {
    function ControlledHarness() {
      const [selectedNodeId, setSelectedNodeId] = useState<string | null>("graph-repr");

      return (
        <KnowledgeMapGraph
          layout={layout}
          onSelectedNodeChange={setSelectedNodeId}
          readingHint="先从结构概念开始，再看遍历方法。"
          selectedNodeId={selectedNodeId}
        />
      );
    }

    render(<ControlledHarness />);

    const controlledSelectedButton = screen.getByRole("button", {
      name: "图表示",
    });
    const controlledNextButton = screen.getByRole("button", {
      name: "树结构",
    });

    expect(controlledSelectedButton).toHaveAttribute("data-selected", "true");

    fireEvent.click(controlledNextButton);

    expect(controlledNextButton).toHaveAttribute("data-selected", "true");
    expect(screen.getByRole("heading", { name: "树结构" })).toBeInTheDocument();
  });

  it("uses a distinct marker id per rendered graph instance", () => {
    const { container } = render(
      <>
        <KnowledgeMapGraph layout={layout} readingHint="先从结构概念开始，再看遍历方法。" />
        <KnowledgeMapGraph layout={layout} readingHint="先从结构概念开始，再看遍历方法。" />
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
    title: "知识图谱",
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
          map_title: "遍历关系图",
          map_mode: "concept_graph",
          nodes: [
            { id: "tree-basic", label: "树结构", kind: "concept" },
            { id: "tree-preorder", label: "先序遍历", kind: "method" },
          ],
          edges: [{ from: "tree-basic", to: "tree-preorder", label: "可用于理解" }],
          focus_nodes: ["tree-basic"],
          reading_hint: "先从结构概念开始，再看遍历方法。",
        })}
      />,
    );

    expect(screen.getByRole("img", { name: "知识图谱" })).toBeInTheDocument();
    expect(screen.getByText("阅读提示")).toBeInTheDocument();
    expect(screen.getAllByText("知识图谱").length).toBeGreaterThan(0);
    expect(screen.getByText("已完成")).toBeInTheDocument();
    expect(screen.getByText("证据摘要")).toBeInTheDocument();
    expect(screen.queryByText(/^提示：/)).not.toBeInTheDocument();
    expect(screen.getByRole("button", { name: "树结构" })).toBeInTheDocument();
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
    expect(screen.queryByText("阅读提示")).not.toBeInTheDocument();
    expect(screen.queryByRole("img", { name: "知识图谱" })).not.toBeInTheDocument();
  });

  it("falls back to textual rendering when graph data has no nodes", () => {
    render(
      <KnowledgeMapCard
        card={createKnowledgeMapCard({
          body_type: "knowledge_map_body",
          map_title: "空图谱",
          map_mode: "concept_graph",
          nodes: [],
          edges: [],
          focus_nodes: [],
          reading_hint: "暂时没有可展示的节点。",
        })}
      />,
    );

    expect(screen.getByText("空图谱")).toBeInTheDocument();
    expect(screen.getByText("提示：暂时没有可展示的节点。")).toBeInTheDocument();
    expect(screen.queryByText("阅读提示")).not.toBeInTheDocument();
    expect(screen.queryByRole("img", { name: "知识图谱" })).not.toBeInTheDocument();
  });
});
