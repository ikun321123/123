from __future__ import annotations

from dataclasses import dataclass
import json
from typing import Literal
from uuid import uuid4

from app.domain import learner_profile_value, validate_schema_payload
from app.domain.models import ResourceCard, RetrievalSnapshot


@dataclass(frozen=True, slots=True)
class _CardSlotDefinition:
    card_type: str
    schema_name: str
    title: str
    subtitle: str
    priority: str
    default_expanded: bool
    retryable: bool
    summary_tags: tuple[str, ...]
    citation_bucket: str
    refresh_label: str | None


CORE_CARD_SLOTS: tuple[_CardSlotDefinition, ...] = (
    _CardSlotDefinition(
        card_type="concept_explainer",
        schema_name="concept_explainer_body",
        title="Why tree traversal and graph search get mixed together",
        subtitle="This first stage builds a clean mental model for traversal vs search.",
        priority="primary",
        default_expanded=True,
        retryable=True,
        summary_tags=("tree", "graph", "BFS", "DFS"),
        citation_bucket="explanation",
        refresh_label="Refresh this explanation",
    ),
    _CardSlotDefinition(
        card_type="knowledge_map",
        schema_name="knowledge_map_body",
        title="Map the relationship between traversal and search",
        subtitle="Use this concept graph to keep level expansion and deep exploration separate.",
        priority="secondary",
        default_expanded=False,
        retryable=True,
        summary_tags=("map", "BFS", "DFS", "traversal"),
        citation_bucket="knowledge-map",
        refresh_label="Refresh this concept map",
    ),
    _CardSlotDefinition(
        card_type="practice_set",
        schema_name="practice_set_body",
        title="Try short checks to separate BFS and DFS",
        subtitle="This stage turns the conceptual distinction into an action you can repeat.",
        priority="action",
        default_expanded=True,
        retryable=True,
        summary_tags=("practice", "BFS", "DFS"),
        citation_bucket="quiz",
        refresh_label="Refresh this practice set",
    ),
    _CardSlotDefinition(
        card_type="code_demo",
        schema_name="code_demo_body",
        title="Anchor the distinction in code",
        subtitle="A minimal code example shows why visit position and data structure both matter.",
        priority="implementation",
        default_expanded=False,
        retryable=True,
        summary_tags=("code", "cpp", "preorder", "queue"),
        citation_bucket="code-demo",
        refresh_label="Refresh this code demo",
    ),
)

EXTENDED_CARD_SLOTS: tuple[_CardSlotDefinition, ...] = (
    _CardSlotDefinition(
        card_type="extension_reading",
        schema_name="extension_reading_body",
        title="Extension reading for deeper understanding",
        subtitle="Use this reading list when you want a broader view beyond the core teaching cards.",
        priority="secondary",
        default_expanded=False,
        retryable=False,
        summary_tags=("reading", "extension", "theory"),
        citation_bucket="knowledge-map",
        refresh_label=None,
    ),
    _CardSlotDefinition(
        card_type="project_brief",
        schema_name="project_brief_body",
        title="Mini practice project",
        subtitle="A lightweight project idea helps turn the current weak topics into an applied task.",
        priority="action",
        default_expanded=False,
        retryable=False,
        summary_tags=("project", "practice", "application"),
        citation_bucket="quiz",
        refresh_label=None,
    ),
    _CardSlotDefinition(
        card_type="media_asset",
        schema_name="media_asset_body",
        title="Storyboard for multimodal explanation",
        subtitle="This is a media-ready explanation plan that can later feed animation or short video generation.",
        priority="implementation",
        default_expanded=False,
        retryable=False,
        summary_tags=("media", "storyboard", "multimodal"),
        citation_bucket="learning-path",
        refresh_label=None,
    ),
)

_BODY_PROMPT_SPECS: dict[str, dict[str, object]] = {
    "concept_explainer_body": {
        "required_fields": (
            "body_type",
            "diagnosis",
            "core_explanation",
            "key_points",
            "common_traps",
            "mini_example",
            "next_bridge",
        ),
        "example": {
            "body_type": "concept_explainer_body",
            "diagnosis": {
                "weak_point_summary": "The learner is mixing traversal order with search strategy.",
                "why_this_happens": "They remember terms separately but have not connected order, structure, and purpose.",
            },
            "core_explanation": {
                "headline": "Separate layer expansion from path-first exploration",
                "paragraphs": [
                    "BFS expands level by level and usually uses a queue.",
                    "DFS follows one path deeply before backtracking.",
                ],
            },
            "key_points": [
                "BFS is layer oriented",
                "DFS is path oriented",
            ],
            "common_traps": [
                "Treating preorder as the same thing as BFS",
            ],
            "mini_example": {
                "prompt": "Which approach naturally finds the shortest path in an unweighted graph?",
                "answer": "BFS",
            },
            "next_bridge": "Use the map next to connect the terms visually.",
        },
    },
    "knowledge_map_body": {
        "required_fields": (
            "body_type",
            "map_title",
            "map_mode",
            "nodes",
            "edges",
            "focus_nodes",
            "reading_hint",
        ),
        "example": {
            "body_type": "knowledge_map_body",
            "map_title": "Traversal and search relationship map",
            "map_mode": "concept_graph",
            "nodes": [
                {"id": "bfs", "label": "BFS", "kind": "method"},
                {"id": "queue", "label": "Queue", "kind": "structure"},
            ],
            "edges": [
                {"from": "bfs", "to": "queue", "label": "uses"},
            ],
            "focus_nodes": ["bfs"],
            "reading_hint": "Focus on how the data structure drives the visit order.",
        },
    },
    "practice_set_body": {
        "required_fields": (
            "body_type",
            "goal",
            "difficulty",
            "questions",
            "success_criteria",
            "next_bridge",
        ),
        "example": {
            "body_type": "practice_set_body",
            "goal": "Check whether the learner can separate BFS from DFS.",
            "difficulty": "foundation",
            "questions": [
                {
                    "question_id": "q_001",
                    "type": "single_answer",
                    "prompt": "Which search expands in layers?",
                    "options": ["BFS", "DFS"],
                    "answer": "BFS",
                    "hint": "Think about queues.",
                }
            ],
            "success_criteria": "The learner can explain both order and data structure.",
            "next_bridge": "Compare your answer with the explanation card.",
        },
    },
    "code_demo_body": {
        "required_fields": (
            "body_type",
            "language",
            "scenario",
            "snippet",
            "line_notes",
            "implementation_focus",
            "common_bug",
            "next_bridge",
        ),
        "example": {
            "body_type": "code_demo_body",
            "language": "cpp",
            "scenario": "Show preorder traversal.",
            "snippet": "visit(root);",
            "line_notes": [{"line_ref": "visit(root);", "note": "This makes the order preorder."}],
            "implementation_focus": ["visit order"],
            "common_bug": "Moving visit changes the traversal type.",
            "next_bridge": "Explain the order in plain language after reading the code.",
        },
    },
    "extension_reading_body": {
        "required_fields": (
            "body_type",
            "reading_items",
        ),
        "example": {
            "body_type": "extension_reading_body",
            "reading_items": [
                {
                    "title": "Compare BFS and DFS in problem solving",
                    "why_it_matters": "Connects the concept to strategy choice.",
                }
            ],
        },
    },
    "project_brief_body": {
        "required_fields": (
            "body_type",
            "project_title",
            "goal",
            "deliverables",
        ),
        "example": {
            "body_type": "project_brief_body",
            "project_title": "Build a tiny traversal study demo",
            "goal": "Turn the weak topic into one small applied task.",
            "deliverables": [
                "Draw the structure",
                "Implement one traversal",
                "Explain the choice of queue or stack",
            ],
        },
    },
    "media_asset_body": {
        "required_fields": (
            "body_type",
            "format",
            "scenes",
        ),
        "example": {
            "body_type": "media_asset_body",
            "format": "storyboard",
            "scenes": [
                {
                    "scene": 1,
                    "visual": "A tree expanding level by level",
                    "narration": "BFS sweeps outward one layer at a time.",
                }
            ],
        },
    },
}


class GenerationAgentClient:
    def __init__(self, *, llm_client=None) -> None:
        self._llm_client = llm_client

    async def generate_tutor_card(
        self,
        *,
        run_id: str,
        stage_id: str,
        learner_profile: dict[str, object],
        snapshot: RetrievalSnapshot,
        learning_path: dict[str, object],
        card_type: Literal["knowledge_map", "practice_set"],
    ) -> ResourceCard:
        return await self.generate_card_for_slot(
            run_id=run_id,
            stage_id=stage_id,
            learner_profile=learner_profile,
            snapshot=snapshot,
            learning_path=learning_path,
            card_type=card_type,
        )

    async def generate_card_for_slot(
        self,
        *,
        run_id: str,
        stage_id: str,
        learner_profile: dict[str, object],
        snapshot: RetrievalSnapshot,
        learning_path: dict[str, object],
        card_type: str,
    ) -> ResourceCard:
        if card_type == "learning_path":
            return self._build_learning_path_card_with_fallback(
                run_id=run_id,
                stage_id=stage_id,
                snapshot=snapshot,
                learning_path=learning_path,
            )

        slot = self._find_slot(card_type)
        return await self._build_generated_card(
            slot=slot,
            run_id=run_id,
            stage_id=stage_id,
            learner_profile=learner_profile,
            snapshot=snapshot,
            learning_path=learning_path,
        )

    async def generate_stage_cards(
        self,
        *,
        run_id: str,
        stage_id: str,
        learner_profile: dict[str, object],
        snapshot: RetrievalSnapshot,
        learning_path: dict[str, object],
    ) -> list[ResourceCard]:
        cards = [
            self._build_learning_path_card_with_fallback(
                run_id=run_id,
                stage_id=stage_id,
                snapshot=snapshot,
                learning_path=learning_path,
            )
        ]
        for slot in CORE_CARD_SLOTS:
            cards.append(
                await self._build_generated_card(
                    slot=slot,
                    run_id=run_id,
                    stage_id=stage_id,
                    learner_profile=learner_profile,
                    snapshot=snapshot,
                    learning_path=learning_path,
                )
            )
        return cards

    def _build_learning_path_card_with_fallback(
        self,
        *,
        run_id: str,
        stage_id: str,
        snapshot: RetrievalSnapshot,
        learning_path: dict[str, object],
    ) -> ResourceCard:
        try:
            return self._build_learning_path_card(
                run_id=run_id,
                stage_id=stage_id,
                snapshot=snapshot,
                learning_path=learning_path,
            )
        except Exception as exc:
            return self._build_failed_learning_path_card(
                run_id=run_id,
                stage_id=stage_id,
                message=str(exc) or "learning_path generation failed",
            )

    async def generate_extended_cards(
        self,
        *,
        run_id: str,
        stage_id: str,
        learner_profile: dict[str, object],
        snapshot: RetrievalSnapshot,
        learning_path: dict[str, object] | None = None,
    ) -> list[ResourceCard]:
        cards: list[ResourceCard] = []
        for slot in EXTENDED_CARD_SLOTS:
            cards.append(
                await self._build_generated_card(
                    slot=slot,
                    run_id=run_id,
                    stage_id=stage_id,
                    learner_profile=learner_profile,
                    snapshot=snapshot,
                    learning_path=learning_path or {},
                )
            )
        return cards

    async def _build_generated_card(
        self,
        *,
        slot: _CardSlotDefinition,
        run_id: str,
        stage_id: str,
        learner_profile: dict[str, object],
        snapshot: RetrievalSnapshot,
        learning_path: dict[str, object],
    ) -> ResourceCard:
        try:
            body = await self._generate_body(
                slot=slot,
                learner_profile=learner_profile,
                snapshot=snapshot,
                learning_path=learning_path,
                stage_id=stage_id,
            )
            normalized_body = validate_schema_payload(slot.schema_name, body)
            return self._build_ready_card(
                slot=slot,
                run_id=run_id,
                stage_id=stage_id,
                snapshot=snapshot,
                body=normalized_body,
            )
        except Exception as exc:
            return self._build_failed_card(
                slot=slot,
                run_id=run_id,
                stage_id=stage_id,
                message=str(exc) or f"{slot.card_type} generation failed",
            )

    async def _generate_body(
        self,
        *,
        slot: _CardSlotDefinition,
        learner_profile: dict[str, object],
        snapshot: RetrievalSnapshot,
        learning_path: dict[str, object],
        stage_id: str,
    ) -> dict[str, object]:
        if self._llm_client is None:
            return self._build_deterministic_body(
                slot=slot,
                learner_profile=learner_profile,
                snapshot=snapshot,
                learning_path=learning_path,
                stage_id=stage_id,
            )
        body = await self._llm_client.generate_structured_json(
            task_type="card_generation_task",
            system_prompt=self._build_body_system_prompt(slot),
            task_context={
                "card_type": slot.card_type,
                "schema_name": slot.schema_name,
                "stage_id": stage_id,
                "learner_profile": learner_profile,
                "learning_path": learning_path,
            },
            grounding_payload=snapshot.to_dict(),
            schema_name=slot.schema_name,
        )
        return self._unwrap_generated_body(body, schema_name=slot.schema_name)

    def _build_body_system_prompt(self, slot: _CardSlotDefinition) -> str:
        prompt_spec = _BODY_PROMPT_SPECS[slot.schema_name]
        required_fields = ", ".join(f'"{field}"' for field in prompt_spec["required_fields"])
        example = json.dumps(prompt_spec["example"], ensure_ascii=True)
        return (
            "Generate only the requested card body as grounded JSON. "
            "Use the frozen retrieval snapshot and learner profile. "
            "Do not invent citations or card shell fields. "
            "Return exactly one top-level JSON object that already matches the target schema. "
            f'The top-level object must include "body_type": "{slot.schema_name}" and the required fields: {required_fields}. '
            'Do not wrap the body inside "answer", "schema_name", "card_type", or another object named after the schema. '
            "Do not add extra top-level fields beyond the schema. "
            "If optional refresh metadata is not needed, omit it. "
            f"Valid example: {example}"
        )

    def _unwrap_generated_body(self, payload: dict[str, object], *, schema_name: str) -> dict[str, object]:
        body = payload
        while isinstance(body, dict):
            if schema_name in body and isinstance(body[schema_name], dict):
                body = body[schema_name]
                continue
            if "answer" in body and isinstance(body["answer"], dict):
                body = body["answer"]
                continue
            break
        return body

    def _build_learning_path_card(
        self,
        *,
        run_id: str,
        stage_id: str,
        snapshot: RetrievalSnapshot,
        learning_path: dict[str, object],
    ) -> ResourceCard:
        body = validate_schema_payload(
            "learning_path_body",
            {
                "body_type": "learning_path_body",
                **learning_path,
                "first_action": "Read the explanation card, then inspect the concept map before attempting the exercises.",
                "why_this_order": "Your current gap is conceptual confusion first, not coding mechanics first.",
            },
        )
        citation = self._pick_citation(snapshot, preferred_bucket="learning-path")
        return ResourceCard(
            card_id=f"card_{uuid4().hex[:10]}",
            run_id=run_id,
            stage_id=stage_id,
            card_type="learning_path",
            title="Your current study path",
            subtitle="This path explains what to learn first and why the order matters.",
            slot_key=f"{stage_id}:learning_path",
            status="ready",
            priority="structural",
            default_expanded=False,
            retryable=False,
            summary_tags=["path", "sequence", "study-plan"],
            citations=[citation],
            source_snapshot_ids=[snapshot.snapshot_id],
            actions=[],
            body=body,
        )

    def _build_failed_learning_path_card(
        self,
        *,
        run_id: str,
        stage_id: str,
        message: str,
    ) -> ResourceCard:
        error_code = "card_validation_failed" if "validation" in message.lower() or "field required" in message.lower() else "card_generation_failed"
        return ResourceCard(
            card_id=f"card_{uuid4().hex[:10]}",
            run_id=run_id,
            stage_id=stage_id,
            card_type="learning_path",
            title="Your current study path",
            subtitle="This path explains what to learn first and why the order matters.",
            slot_key=f"{stage_id}:learning_path",
            status="failed",
            priority="structural",
            default_expanded=False,
            retryable=False,
            error={
                "code": error_code,
                "message": message,
                "recover_hint": "Retry learning-path assembly with the same stable slot.",
            },
            summary_tags=["path", "sequence", "study-plan"],
            citations=[],
            source_snapshot_ids=[],
            actions=[],
            body={},
        )

    def _build_ready_card(
        self,
        *,
        slot: _CardSlotDefinition,
        run_id: str,
        stage_id: str,
        snapshot: RetrievalSnapshot,
        body: dict[str, object],
    ) -> ResourceCard:
        return ResourceCard(
            card_id=f"card_{uuid4().hex[:10]}",
            run_id=run_id,
            stage_id=stage_id,
            card_type=slot.card_type,
            title=slot.title,
            subtitle=slot.subtitle,
            slot_key=f"{stage_id}:{slot.card_type}",
            status="ready",
            priority=slot.priority,
            default_expanded=slot.default_expanded,
            retryable=slot.retryable,
            summary_tags=list(slot.summary_tags),
            citations=[self._pick_citation(snapshot, preferred_bucket=slot.citation_bucket)],
            source_snapshot_ids=[snapshot.snapshot_id],
            actions=self._actions_for(slot),
            body=body,
        )

    def _build_failed_card(
        self,
        *,
        slot: _CardSlotDefinition,
        run_id: str,
        stage_id: str,
        message: str,
    ) -> ResourceCard:
        error_code = "card_validation_failed" if "validation" in message.lower() or "field required" in message.lower() else "card_generation_failed"
        return ResourceCard(
            card_id=f"card_{uuid4().hex[:10]}",
            run_id=run_id,
            stage_id=stage_id,
            card_type=slot.card_type,
            title=slot.title,
            subtitle=slot.subtitle,
            slot_key=f"{stage_id}:{slot.card_type}",
            status="failed",
            priority=slot.priority,
            default_expanded=slot.default_expanded,
            retryable=slot.retryable,
            error={
                "code": error_code,
                "message": message,
                "recover_hint": "Retry this card generation with the same stable slot.",
            },
            summary_tags=list(slot.summary_tags),
            citations=[],
            source_snapshot_ids=[],
            actions=self._actions_for(slot),
            body={},
        )

    def _actions_for(self, slot: _CardSlotDefinition) -> list[dict[str, str]]:
        if not slot.refresh_label:
            return []
        return [{"action_id": "regenerate-card", "label": slot.refresh_label, "kind": "regenerate_card"}]

    def _find_slot(self, card_type: str) -> _CardSlotDefinition:
        for slot in (*CORE_CARD_SLOTS, *EXTENDED_CARD_SLOTS):
            if slot.card_type == card_type:
                return slot
        raise ValueError(f"Unknown card type: {card_type}")

    def _pick_citation(self, snapshot: RetrievalSnapshot, *, preferred_bucket: str) -> dict[str, str]:
        bucket = snapshot.affinity_buckets.get(preferred_bucket, [])
        source = bucket[0] if bucket else snapshot.matched_units[0]
        return {
            "unit_id": str(source["unit_id"]),
            "version": str(source.get("version", snapshot.knowledge_version)),
            "label": str(source["unit_id"]).replace("-", " "),
            "reason": f"Generated from retrieval bucket: {preferred_bucket}",
        }

    def _build_deterministic_body(
        self,
        *,
        slot: _CardSlotDefinition,
        learner_profile: dict[str, object],
        snapshot: RetrievalSnapshot,
        learning_path: dict[str, object],
        stage_id: str,
    ) -> dict[str, object]:
        weak_topics = [
            str(topic)
            for topic in learner_profile_value(
                learner_profile,
                "weak_topics",
                ["tree", "graph"],
            )
        ]
        topic_text = " and ".join(weak_topics[:2]) if weak_topics else "your current weak topics"
        if slot.card_type == "concept_explainer":
            return {
                "body_type": "concept_explainer_body",
                "diagnosis": {
                    "weak_point_summary": f"You are currently mixing {topic_text}.",
                    "why_this_happens": "You remember vocabulary pieces, but the visit order, data structure, and use case are not yet connected.",
                },
                "core_explanation": {
                    "headline": "Separate level-by-level expansion from depth-first path exploration",
                    "paragraphs": [
                        "BFS expands outward in layers and usually relies on a queue.",
                        "DFS dives down one path first and backtracks later.",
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
                    "answer": "Because it expands layer by layer and usually relies on a queue.",
                },
                "next_bridge": "Next we connect the concepts to practice so the distinction sticks under pressure.",
            }
        if slot.card_type == "knowledge_map":
            return {
                "body_type": "knowledge_map_body",
                "map_title": "Traversal and search relationship map",
                "map_mode": "concept_graph",
                "nodes": [
                    {"id": "bfs", "label": "BFS", "kind": "method"},
                    {"id": "dfs", "label": "DFS", "kind": "method"},
                    {"id": "level_order", "label": "Level-order traversal", "kind": "concept"},
                    {"id": "preorder", "label": "Preorder traversal", "kind": "concept"},
                ],
                "edges": [
                    {"from": "level_order", "to": "bfs", "label": "resembles"},
                    {"from": "preorder", "to": "dfs", "label": "resembles"},
                ],
                "focus_nodes": ["bfs", "dfs", "level_order", "preorder"],
                "reading_hint": "Focus on the difference between layer expansion and path-first exploration.",
            }
        if slot.card_type == "practice_set":
            return {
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
            }
        if slot.card_type == "code_demo":
            return {
                "body_type": "code_demo_body",
                "language": "cpp",
                "scenario": "Use the smallest recursive template to demonstrate preorder traversal.",
                "snippet": "void preorder(TreeNode* root) {\n  if (!root) return;\n  visit(root);\n  preorder(root->left);\n  preorder(root->right);\n}",
                "line_notes": [{"line_ref": "visit(root);", "note": "This line makes the traversal preorder rather than inorder or postorder."}],
                "implementation_focus": ["base case first", "visit before recursive descent", "left and right subtree order"],
                "common_bug": "Placing visit between the recursive calls turns the pattern into inorder traversal.",
                "next_bridge": "After reading this code, return to the practice card and explain the order in plain language.",
            }
        if slot.card_type == "extension_reading":
            return {
                "body_type": "extension_reading_body",
                "reading_items": [
                    {"title": "Compare BFS and DFS in problem solving", "why_it_matters": "Helps connect conceptual differences to question strategy."},
                    {"title": "Review tree traversal patterns with code traces", "why_it_matters": "Strengthens the jump from concept to implementation."},
                ],
            }
        if slot.card_type == "project_brief":
            return {
                "body_type": "project_brief_body",
                "project_title": f"Build a tiny study demo around {topic_text}",
                "goal": "Use one small implementation task to connect concept, traversal strategy, and debugging habits.",
                "deliverables": ["Draw the main data structure", "Implement one traversal or search path", "Explain why you chose queue or recursion"],
            }
        return {
            "body_type": "media_asset_body",
            "format": "storyboard",
            "scenes": [
                {"scene": 1, "visual": "Show a tree expanding level by level", "narration": "Explain why BFS feels like a layer-by-layer sweep."},
                {"scene": 2, "visual": "Show a path diving deep before backtracking", "narration": "Contrast DFS as a path-first exploration pattern."},
            ],
        }
