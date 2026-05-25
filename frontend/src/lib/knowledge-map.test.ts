import { describe, expect, it } from "vitest";

import type { KnowledgeMapBody } from "@/src/lib/types";
import {
  buildKnowledgeMapLayout,
  clusterNodesByTopic,
  getKnowledgeMapBody,
  isKnowledgeMapBody,
} from "@/src/lib/knowledge-map";

function createKnowledgeMapBody(overrides: Partial<KnowledgeMapBody> = {}): KnowledgeMapBody {
  return {
    body_type: "knowledge_map_body",
    map_title: "Traversal and search",
    map_mode: "concept_graph",
    nodes: [
      { id: "tree-basic", label: "Tree Structure", kind: "concept" },
      { id: "tree-preorder", label: "Preorder Traversal", kind: "method" },
      { id: "graph-repr", label: "Graph Representation", kind: "concept" },
      { id: "graph-bfs", label: "Graph BFS", kind: "method" },
      { id: "sorting-merge", label: "Merge Sort", kind: "method" },
      { id: "sorting-shared", label: "Sorting Stability", kind: "concept" },
      { id: "dp-intro", label: "Dynamic Programming", kind: "concept" },
    ],
    edges: [
      { from: "tree-basic", to: "tree-preorder", label: "traversed by" },
      { from: "graph-repr", to: "graph-bfs", label: "enables" },
      { from: "sorting-shared", to: "sorting-merge", label: "guides" },
      { from: "graph-bfs", to: "missing-node", label: "ignored" },
    ],
    focus_nodes: ["tree-basic", "graph-repr", "missing-focus"],
    reading_hint: "Start from structures.",
    ...overrides,
  };
}

describe("knowledge map body typing", () => {
  it("recognizes a valid knowledge map body", () => {
    const body: KnowledgeMapBody = {
      body_type: "knowledge_map_body",
      map_title: "遍历关系",
      map_mode: "concept_graph",
      nodes: [{ id: "tree-basic", label: "树结构", kind: "concept" }],
      edges: [],
      focus_nodes: ["tree-basic"],
      reading_hint: "先看结构。",
    };

    expect(isKnowledgeMapBody(body)).toBe(true);
    expect(getKnowledgeMapBody(body)?.map_title).toBe("遍历关系");
  });

  it("rejects bodies missing required graph arrays", () => {
    expect(
      isKnowledgeMapBody({
        body_type: "knowledge_map_body",
        map_title: "Broken graph",
        map_mode: "concept_graph",
        focus_nodes: ["tree-basic"],
        reading_hint: "This should still fail.",
      }),
    ).toBe(false);
  });

  it("returns null for clearly invalid input", () => {
    expect(getKnowledgeMapBody(null)).toBeNull();
  });

  it("rejects bodies with duplicate node ids", () => {
    expect(
      isKnowledgeMapBody(
        createKnowledgeMapBody({
          nodes: [
            { id: "tree-basic", label: "Tree Structure", kind: "concept" },
            { id: "tree-basic", label: "Tree Duplicate", kind: "method" },
          ],
          edges: [],
          focus_nodes: ["tree-basic"],
        }),
      ),
    ).toBe(false);
  });

  it("rejects bodies with focus nodes that do not exist", () => {
    expect(isKnowledgeMapBody(createKnowledgeMapBody())).toBe(false);
  });

  it("rejects bodies with dangling edges", () => {
    expect(
      isKnowledgeMapBody(
        createKnowledgeMapBody({
          focus_nodes: ["tree-basic", "graph-repr"],
        }),
      ),
    ).toBe(false);
  });
});

describe("knowledge map layout", () => {
  const body: KnowledgeMapBody = {
    body_type: "knowledge_map_body",
    map_title: "Traversal and search",
    map_mode: "concept_graph",
    nodes: [
      { id: "tree-basic", label: "Tree Structure", kind: "concept" },
      { id: "tree-preorder", label: "Preorder Traversal", kind: "method" },
      { id: "graph-repr", label: "Graph Representation", kind: "concept" },
      { id: "graph-bfs", label: "Graph BFS", kind: "method" },
      { id: "sorting-merge", label: "Merge Sort", kind: "method" },
      { id: "sorting-shared", label: "Sorting Stability", kind: "concept" },
      { id: "dp-intro", label: "Dynamic Programming", kind: "concept" },
    ],
    edges: [
      { from: "tree-basic", to: "tree-preorder", label: "traversed by" },
      { from: "graph-repr", to: "graph-bfs", label: "enables" },
      { from: "sorting-shared", to: "sorting-merge", label: "guides" },
    ],
    focus_nodes: ["tree-basic", "graph-repr"],
    reading_hint: "Start from structures.",
  };

  it("clusters nodes by semantic topic prefix with other as fallback", () => {
    const clusters = clusterNodesByTopic(body.nodes);

    expect(clusters.map((cluster) => cluster.key)).toEqual([
      "tree",
      "graph",
      "sorting",
      "other",
    ]);
  });

  it("uses deterministic ordering inside same-kind groups", () => {
    const clusters = clusterNodesByTopic([
      { id: "other-zeta", label: "Zeta Topic", kind: "concept" },
      { id: "other-alpha-2", label: "Alpha Topic", kind: "concept" },
      { id: "other-alpha-1", label: "Alpha Topic", kind: "concept" },
      { id: "other-method", label: "Apply Topic", kind: "method" },
    ]);

    expect(clusters).toHaveLength(1);
    expect(clusters[0].nodes.map((node) => node.id)).toEqual([
      "other-alpha-1",
      "other-alpha-2",
      "other-zeta",
      "other-method",
    ]);
  });

  it("places concept nodes before method nodes inside each cluster", () => {
    const layout = buildKnowledgeMapLayout(body);
    const treeNodes = layout.clusters.find((cluster) => cluster.key === "tree")!.nodes;
    const sortingNodes = layout.clusters.find((cluster) => cluster.key === "sorting")!.nodes;

    expect(treeNodes.map((node) => node.id)).toEqual(["tree-basic", "tree-preorder"]);
    expect(sortingNodes.map((node) => node.id)).toEqual([
      "sorting-shared",
      "sorting-merge",
    ]);
  });

  it("marks only declared valid focus nodes during layout", () => {
    const layout = buildKnowledgeMapLayout(body);

    expect(layout.nodesById["tree-basic"].isFocus).toBe(true);
    expect(layout.nodesById["graph-bfs"].isFocus).toBe(false);
    expect(layout.edges.map((edge) => edge.label)).toEqual([
      "traversed by",
      "enables",
      "guides",
    ]);
  });

  it("returns stable positioned nodes and exact edge paths", () => {
    const layout = buildKnowledgeMapLayout(body);

    expect(layout.width).toBe(672);
    expect(layout.height).toBe(164);
    expect(layout.clusters.map((cluster) => cluster.key)).toEqual([
      "tree",
      "graph",
      "sorting",
      "other",
    ]);
    expect(layout.nodesById["tree-basic"]).toMatchObject({
      topic: "tree",
      x: 20,
      y: 20,
      width: 140,
      height: 56,
      isFocus: true,
    });
    expect(layout.nodesById["tree-preorder"]).toMatchObject({
      topic: "tree",
      x: 20,
      y: 88,
    });
    expect(layout.nodesById["graph-repr"]).toMatchObject({
      topic: "graph",
      x: 184,
      y: 20,
      isFocus: true,
    });
    expect(layout.nodesById["graph-bfs"]).toMatchObject({
      topic: "graph",
      x: 184,
      y: 88,
      isFocus: false,
    });
    expect(layout.edges[0].path).toBe(
      "M 90 76 C 90 82, 90 82, 90 88",
    );
    expect(layout.edges[1].path).toBe(
      "M 254 76 C 254 82, 254 82, 254 88",
    );
    expect(layout.edges[2].path).toBe(
      "M 418 76 C 418 82, 418 82, 418 88",
    );
  });

  it("uses horizontal routing for cross-cluster edges", () => {
    const crossClusterLayout = buildKnowledgeMapLayout({
      ...body,
      edges: [{ from: "tree-basic", to: "graph-repr", label: "relates to" }],
    });

    expect(crossClusterLayout.edges).toHaveLength(1);
    expect(crossClusterLayout.edges[0].path).toBe(
      "M 160 48 C 172 48, 172 48, 184 48",
    );
  });

  it("supports upward routing for same-cluster edges that point to an earlier node", () => {
    const upwardLayout = buildKnowledgeMapLayout({
      ...body,
      edges: [{ from: "tree-preorder", to: "tree-basic", label: "returns to" }],
    });

    expect(upwardLayout.edges[0].path).toBe(
      "M 90 88 C 90 82, 90 82, 90 76",
    );
  });

  it("supports right-to-left routing for cross-cluster edges that point backward", () => {
    const reverseLayout = buildKnowledgeMapLayout({
      ...body,
      edges: [{ from: "graph-repr", to: "tree-basic", label: "depends on" }],
    });

    expect(reverseLayout.edges[0].path).toBe(
      "M 184 48 C 172 48, 172 48, 160 48",
    );
  });
});
