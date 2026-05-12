from __future__ import annotations

from uuid import uuid4

from app.domain.models import ResourceCard, RetrievalSnapshot


class GenerationAgentClient:
    def generate_stage_cards(
        self,
        *,
        run_id: str,
        stage_id: str,
        learner_profile: dict[str, object],
        snapshot: RetrievalSnapshot,
        learning_path: dict[str, object],
    ) -> list[ResourceCard]:
        return [
            self._build_learning_path_card(run_id=run_id, stage_id=stage_id, snapshot=snapshot, learning_path=learning_path),
            self._build_concept_explainer_card(run_id=run_id, stage_id=stage_id, snapshot=snapshot, learner_profile=learner_profile),
            self._build_knowledge_map_card(run_id=run_id, stage_id=stage_id, snapshot=snapshot),
            self._build_practice_set_card(run_id=run_id, stage_id=stage_id, snapshot=snapshot),
            self._build_code_demo_card(run_id=run_id, stage_id=stage_id, snapshot=snapshot),
        ]

    def generate_extended_cards(
        self,
        *,
        run_id: str,
        stage_id: str,
        learner_profile: dict[str, object],
        snapshot: RetrievalSnapshot,
    ) -> list[ResourceCard]:
        return [
            self._build_extension_reading_card(run_id=run_id, stage_id=stage_id, snapshot=snapshot),
            self._build_project_brief_card(run_id=run_id, stage_id=stage_id, learner_profile=learner_profile, snapshot=snapshot),
            self._build_media_asset_card(run_id=run_id, stage_id=stage_id, snapshot=snapshot),
        ]

    def _build_learning_path_card(
        self,
        *,
        run_id: str,
        stage_id: str,
        snapshot: RetrievalSnapshot,
        learning_path: dict[str, object],
    ) -> ResourceCard:
        citation = self._pick_citation(snapshot, preferred_bucket="learning-path")
        return ResourceCard(
            card_id=f"card_{uuid4().hex[:10]}",
            run_id=run_id,
            stage_id=stage_id,
            card_type="learning_path",
            title="Your current study path",
            subtitle="This path explains what to learn first and why the order matters.",
            status="ready",
            priority="structural",
            default_expanded=False,
            retryable=False,
            summary_tags=["path", "sequence", "study-plan"],
            citations=[citation],
            source_snapshot_ids=[snapshot.snapshot_id],
            actions=[],
            body={
                "body_type": "learning_path_body",
                **learning_path,
                "first_action": "Read the explanation card, then inspect the concept map before attempting the exercises.",
                "why_this_order": "Your current gap is conceptual confusion first, not coding mechanics first.",
            },
        )

    def _build_concept_explainer_card(
        self,
        *,
        run_id: str,
        stage_id: str,
        snapshot: RetrievalSnapshot,
        learner_profile: dict[str, object],
    ) -> ResourceCard:
        citation = self._pick_citation(snapshot, preferred_bucket="explanation")
        weak_topics = learner_profile.get("weak_topics", ["tree", "graph"])
        topic_text = " and ".join(str(topic) for topic in weak_topics[:2])
        return ResourceCard(
            card_id=f"card_{uuid4().hex[:10]}",
            run_id=run_id,
            stage_id=stage_id,
            card_type="concept_explainer",
            title=f"Why {topic_text} get mixed together",
            subtitle="This first stage builds a clean mental model for traversal vs search.",
            status="ready",
            priority="primary",
            default_expanded=True,
            retryable=True,
            summary_tags=["tree", "graph", "BFS", "DFS"],
            citations=[citation],
            source_snapshot_ids=[snapshot.snapshot_id],
            actions=[
                {
                    "action_id": "regenerate-card",
                    "label": "Refresh this explanation",
                    "kind": "regenerate_card",
                }
            ],
            body={
                "body_type": "concept_explainer_body",
                "diagnosis": {
                    "weak_point_summary": "You are currently mixing tree traversal order with graph search strategy.",
                    "why_this_happens": "You remember parts of the vocabulary, but the access order, data structure, and use case are not yet connected into one model.",
                },
                "core_explanation": {
                    "headline": "Separate level-by-level expansion from depth-first path exploration",
                    "paragraphs": [
                        "Level-order traversal and BFS both move outward in layers and usually rely on a queue.",
                        "Preorder traversal and DFS both feel like diving down a path first, but they are not identical because the structures and visitation moments differ.",
                    ],
                },
                "key_points": [
                    "BFS emphasizes level expansion",
                    "DFS emphasizes dive first, backtrack later",
                    "Tree traversal also depends on where you record visit order",
                ],
                "common_traps": [
                    "Treating left-right child order as if it were level order",
                    "Memorizing DFS and recursion templates as one identical behavior",
                ],
                "mini_example": {
                    "prompt": "Why does level-order traversal feel closer to BFS than preorder traversal?",
                    "answer": "Because it expands layer by layer and usually relies on a queue rather than committing to one deep path first.",
                },
                "next_bridge": "Next we connect the concepts to practice so the distinction sticks under pressure.",
            },
        )

    def _build_knowledge_map_card(self, *, run_id: str, stage_id: str, snapshot: RetrievalSnapshot) -> ResourceCard:
        citation = self._pick_citation(snapshot, preferred_bucket="knowledge-map")
        return ResourceCard(
            card_id=f"card_{uuid4().hex[:10]}",
            run_id=run_id,
            stage_id=stage_id,
            card_type="knowledge_map",
            title="Map the relationship between traversal and search",
            subtitle="Use this concept graph to keep level expansion and deep exploration separate.",
            status="ready",
            priority="secondary",
            default_expanded=False,
            retryable=True,
            summary_tags=["map", "BFS", "DFS", "traversal"],
            citations=[citation],
            source_snapshot_ids=[snapshot.snapshot_id],
            actions=[
                {
                    "action_id": "regenerate-card",
                    "label": "Refresh this concept map",
                    "kind": "regenerate_card",
                }
            ],
            body={
                "body_type": "knowledge_map_body",
                "map_title": "Traversal and search relationship map",
                "map_mode": "concept_graph",
                "nodes": [
                    {"id": "bfs", "label": "BFS", "kind": "method"},
                    {"id": "dfs", "label": "DFS", "kind": "method"},
                    {"id": "level_order", "label": "Level-order traversal", "kind": "concept"},
                    {"id": "preorder", "label": "Preorder traversal", "kind": "concept"},
                    {"id": "queue", "label": "Queue", "kind": "structure"},
                    {"id": "stack", "label": "Stack / recursion", "kind": "structure"},
                ],
                "edges": [
                    {"from": "level_order", "to": "bfs", "label": "resembles"},
                    {"from": "preorder", "to": "dfs", "label": "resembles"},
                    {"from": "bfs", "to": "queue", "label": "uses"},
                    {"from": "dfs", "to": "stack", "label": "uses"},
                ],
                "focus_nodes": ["bfs", "dfs", "level_order", "preorder"],
                "reading_hint": "Focus on the difference between layer expansion and path-first exploration.",
            },
        )

    def _build_practice_set_card(self, *, run_id: str, stage_id: str, snapshot: RetrievalSnapshot) -> ResourceCard:
        citation = self._pick_citation(snapshot, preferred_bucket="quiz")
        return ResourceCard(
            card_id=f"card_{uuid4().hex[:10]}",
            run_id=run_id,
            stage_id=stage_id,
            card_type="practice_set",
            title="Try 2 short checks to separate BFS and DFS",
            subtitle="This stage turns the conceptual distinction into an action you can repeat.",
            status="ready",
            priority="action",
            default_expanded=True,
            retryable=True,
            summary_tags=["practice", "BFS", "DFS"],
            citations=[citation],
            source_snapshot_ids=[snapshot.snapshot_id],
            actions=[
                {
                    "action_id": "regenerate-card",
                    "label": "Refresh this practice set",
                    "kind": "regenerate_card",
                }
            ],
            body={
                "body_type": "practice_set_body",
                "goal": "Use the smallest possible exercise set to verify whether you can separate layered expansion from deep path exploration.",
                "difficulty": "foundation",
                "questions": [
                    {
                        "question_id": "q_bfs_001",
                        "type": "single_answer",
                        "prompt": "In an unweighted graph, which search is usually preferred when the goal is the fewest number of steps?",
                        "options": ["BFS", "DFS"],
                        "answer": "BFS",
                        "hint": "Think about which method naturally expands one layer at a time.",
                    },
                    {
                        "question_id": "q_dfs_002",
                        "type": "short_answer",
                        "prompt": "Why is DFS a better fit when you want to go as far as possible down one route before backing up?",
                        "hint": "Explain it using recursion or an explicit stack.",
                    },
                ],
                "success_criteria": "You can explain both the data structure used and the difference in visit order.",
                "next_bridge": "After the practice check, revisit the key idea and see whether your explanation still matches it.",
            },
        )

    def _build_code_demo_card(self, *, run_id: str, stage_id: str, snapshot: RetrievalSnapshot) -> ResourceCard:
        citation = self._pick_citation(snapshot, preferred_bucket="code-demo")
        return ResourceCard(
            card_id=f"card_{uuid4().hex[:10]}",
            run_id=run_id,
            stage_id=stage_id,
            card_type="code_demo",
            title="Anchor the distinction in code",
            subtitle="A minimal code example shows why visit position and data structure both matter.",
            status="ready",
            priority="implementation",
            default_expanded=False,
            retryable=True,
            summary_tags=["code", "cpp", "preorder", "queue"],
            citations=[citation],
            source_snapshot_ids=[snapshot.snapshot_id],
            actions=[
                {
                    "action_id": "regenerate-card",
                    "label": "Refresh this code demo",
                    "kind": "regenerate_card",
                }
            ],
            body={
                "body_type": "code_demo_body",
                "language": "cpp",
                "scenario": "Use the smallest recursive template to demonstrate preorder traversal.",
                "snippet": "void preorder(TreeNode* root) {\n  if (!root) return;\n  visit(root);\n  preorder(root->left);\n  preorder(root->right);\n}",
                "line_notes": [
                    {
                        "line_ref": "visit(root);",
                        "note": "This line makes the traversal preorder rather than inorder or postorder.",
                    }
                ],
                "implementation_focus": [
                    "base case first",
                    "visit before recursive descent",
                    "left and right subtree order",
                ],
                "common_bug": "Placing visit between the recursive calls turns the pattern into inorder traversal.",
                "next_bridge": "After reading this code, return to the practice card and explain the order in plain language.",
            },
        )

    def _build_extension_reading_card(self, *, run_id: str, stage_id: str, snapshot: RetrievalSnapshot) -> ResourceCard:
        citation = self._pick_citation(snapshot, preferred_bucket="knowledge-map")
        return ResourceCard(
            card_id=f"card_{uuid4().hex[:10]}",
            run_id=run_id,
            stage_id=stage_id,
            card_type="extension_reading",
            title="Extension reading for deeper understanding",
            subtitle="Use this reading list when you want a slightly broader view beyond the core teaching cards.",
            status="ready",
            priority="secondary",
            default_expanded=False,
            retryable=False,
            summary_tags=["reading", "extension", "theory"],
            citations=[citation],
            source_snapshot_ids=[snapshot.snapshot_id],
            actions=[],
            body={
                "body_type": "extension_reading_body",
                "reading_items": [
                    {
                        "title": "Compare BFS and DFS in problem solving",
                        "why_it_matters": "Helps connect conceptual differences to question strategy.",
                    },
                    {
                        "title": "Review tree traversal patterns with code traces",
                        "why_it_matters": "Strengthens the jump from concept to implementation.",
                    },
                ],
            },
        )

    def _build_project_brief_card(
        self,
        *,
        run_id: str,
        stage_id: str,
        learner_profile: dict[str, object],
        snapshot: RetrievalSnapshot,
    ) -> ResourceCard:
        citation = self._pick_citation(snapshot, preferred_bucket="quiz")
        weak_topics = [str(topic) for topic in learner_profile.get("weak_topics", [])]
        topic_text = ", ".join(weak_topics[:2]) if weak_topics else "current weak topics"
        return ResourceCard(
            card_id=f"card_{uuid4().hex[:10]}",
            run_id=run_id,
            stage_id=stage_id,
            card_type="project_brief",
            title="Mini practice project",
            subtitle="A lightweight project idea helps turn the current weak topics into an applied task.",
            status="ready",
            priority="action",
            default_expanded=False,
            retryable=False,
            summary_tags=["project", "practice", "application"],
            citations=[citation],
            source_snapshot_ids=[snapshot.snapshot_id],
            actions=[],
            body={
                "body_type": "project_brief_body",
                "project_title": f"Build a tiny study demo around {topic_text}",
                "goal": "Use one small implementation task to connect concept, traversal strategy, and debugging habits.",
                "deliverables": [
                    "Draw the main data structure",
                    "Implement one traversal or search path",
                    "Explain why you chose queue or recursion",
                ],
            },
        )

    def _build_media_asset_card(self, *, run_id: str, stage_id: str, snapshot: RetrievalSnapshot) -> ResourceCard:
        citation = self._pick_citation(snapshot, preferred_bucket="learning-path")
        return ResourceCard(
            card_id=f"card_{uuid4().hex[:10]}",
            run_id=run_id,
            stage_id=stage_id,
            card_type="media_asset",
            title="Storyboard for multimodal explanation",
            subtitle="This is a media-ready explanation plan that can later feed animation or short video generation.",
            status="ready",
            priority="implementation",
            default_expanded=False,
            retryable=False,
            summary_tags=["media", "storyboard", "multimodal"],
            citations=[citation],
            source_snapshot_ids=[snapshot.snapshot_id],
            actions=[],
            body={
                "body_type": "media_asset_body",
                "format": "storyboard",
                "scenes": [
                    {
                        "scene": 1,
                        "visual": "Show a tree expanding level by level",
                        "narration": "Explain why BFS feels like a layer-by-layer sweep.",
                    },
                    {
                        "scene": 2,
                        "visual": "Show a path diving deep before backtracking",
                        "narration": "Contrast DFS as a path-first exploration pattern.",
                    },
                ],
            },
        )

    def _pick_citation(self, snapshot: RetrievalSnapshot, *, preferred_bucket: str) -> dict[str, str]:
        bucket = snapshot.affinity_buckets.get(preferred_bucket, [])
        source = bucket[0] if bucket else snapshot.matched_units[0]
        return {
            "unit_id": str(source["unit_id"]),
            "version": str(source.get("version", snapshot.knowledge_version)),
            "label": str(source["unit_id"]).replace("-", " "),
            "reason": f"Generated from retrieval bucket: {preferred_bucket}",
        }
