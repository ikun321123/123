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
        title="为什么树的遍历和图的搜索容易混淆",
        subtitle="这一阶段先帮你建立“遍历”和“搜索”之间清晰稳定的认知框架。",
        priority="primary",
        default_expanded=True,
        retryable=True,
        summary_tags=("tree", "graph", "BFS", "DFS"),
        citation_bucket="explanation",
        refresh_label="刷新这张讲解卡",
    ),
    _CardSlotDefinition(
        card_type="knowledge_map",
        schema_name="knowledge_map_body",
        title="梳理遍历与搜索之间的关系图",
        subtitle="用关系图把按层扩展与沿路径深入这两种思路清楚地区分开。",
        priority="secondary",
        default_expanded=False,
        retryable=True,
        summary_tags=("map", "BFS", "DFS", "traversal"),
        citation_bucket="knowledge-map",
        refresh_label="刷新这张关系图",
    ),
    _CardSlotDefinition(
        card_type="practice_set",
        schema_name="practice_set_body",
        title="用短练习区分 BFS 和 DFS",
        subtitle="把概念上的区别转成可以反复检验的练习动作。",
        priority="action",
        default_expanded=True,
        retryable=True,
        summary_tags=("practice", "BFS", "DFS"),
        citation_bucket="quiz",
        refresh_label="刷新这组练习",
    ),
    _CardSlotDefinition(
        card_type="code_demo",
        schema_name="code_demo_body",
        title="用代码示例固定关键区别",
        subtitle="用最小代码示例说明访问时机和数据结构为什么同样重要。",
        priority="implementation",
        default_expanded=False,
        retryable=True,
        summary_tags=("code", "cpp", "preorder", "queue"),
        citation_bucket="code-demo",
        refresh_label="刷新这段代码示例",
    ),
)

EXTENDED_CARD_SLOTS: tuple[_CardSlotDefinition, ...] = (
    _CardSlotDefinition(
        card_type="extension_reading",
        schema_name="extension_reading_body",
        title="延伸阅读建议",
        subtitle="如果你想进一步加深理解，可以从这里继续扩展。",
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
        title="小型学习任务",
        subtitle="把当前薄弱点转成一个轻量但可落地的应用练习。",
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
        title="多模态讲解分镜",
        subtitle="这份分镜可以继续用于动画、短视频或课堂展示内容生成。",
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
                "weak_point_summary": "学习者正在把遍历顺序和搜索策略混在一起。",
                "why_this_happens": "记住了术语，但还没有把访问顺序、数据结构和使用目的真正连起来。",
            },
            "core_explanation": {
                "headline": "把按层扩展和沿路径深入这两种思路分开",
                "paragraphs": [
                    "BFS 通常一层一层向外扩展，常配合队列使用。",
                    "DFS 往往先沿一条路径持续深入，再逐步回退。",
                ],
            },
            "key_points": [
                "BFS 更强调按层推进",
                "DFS 更强调沿路径深入",
            ],
            "common_traps": [
                "把先序遍历直接等同于 BFS",
            ],
            "mini_example": {
                "prompt": "在无权图里，哪一种方法更自然地找到最短路径？",
                "answer": "BFS",
            },
            "next_bridge": "接下来可以用关系图把这些术语重新连起来。",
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
            "map_title": "遍历与搜索关系图",
            "map_mode": "concept_graph",
            "nodes": [
                {"id": "bfs", "label": "BFS", "kind": "method"},
                {"id": "queue", "label": "队列", "kind": "structure"},
            ],
            "edges": [
                {"from": "bfs", "to": "queue", "label": "使用"},
            ],
            "focus_nodes": ["bfs"],
            "reading_hint": "重点观察数据结构如何推动访问顺序变化。",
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
            "goal": "检查学习者是否已经能稳定地区分 BFS 和 DFS。",
            "difficulty": "foundation",
            "questions": [
                {
                    "question_id": "q_001",
                    "type": "single_answer",
                    "prompt": "哪一种搜索方式会按层推进？",
                    "options": ["BFS", "DFS"],
                    "answer": "BFS",
                    "hint": "想想队列的推进方式。",
                }
            ],
            "success_criteria": "学习者能同时解释访问顺序和所用数据结构。",
            "next_bridge": "答完以后回到讲解卡，再复述一遍关键区别。",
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
            "scenario": "说明先序遍历的最小递归模板。",
            "snippet": "visit(root);",
            "line_notes": [{"line_ref": "visit(root);", "note": "这一行决定了当前顺序是先序。"}],
            "implementation_focus": ["访问动作的位置"],
            "common_bug": "如果把 visit 挪到后面，遍历类型就会变化。",
            "next_bridge": "看完代码后，用自己的话解释这个访问顺序。",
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
                    "title": "BFS 与 DFS 的策略比较",
                    "why_it_matters": "帮助你把概念区别延伸到题型选择上。",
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
            "project_title": "做一个小型遍历学习演示",
            "goal": "把当前薄弱点转成一个可以动手完成的小任务。",
            "deliverables": [
                "画出主要数据结构",
                "实现一种遍历或搜索",
                "说明为什么选择队列或栈",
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
                    "visual": "一棵树按层逐步向外展开",
                    "narration": "BFS 的核心感受就是一层一层向外推进。",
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
                message=str(exc) or "学习路径生成失败",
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
                message=str(exc) or f"{slot.card_type} 生成失败",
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
        example = json.dumps(prompt_spec["example"], ensure_ascii=False)
        return (
            "请只生成当前请求卡片的正文 JSON。"
            "请严格基于冻结的知识检索快照和学习者画像作答。"
            "不要编造引用信息，也不要生成卡片外壳字段。"
            "返回值必须是且只能是一个已经符合目标 schema 的顶层 JSON 对象。"
            f'顶层对象必须包含 "body_type": "{slot.schema_name}"，并包含以下必填字段：{required_fields}。'
            '不要把正文包在 "answer"、"schema_name"、"card_type" 或任何以 schema 命名的外层对象里。'
            "不要添加 schema 之外的额外顶层字段。"
            "如果不需要刷新相关元数据，可以直接省略。"
            f"合法示例：{example}"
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
                "first_action": "先看讲解卡，再看关系图，最后做练习。",
                "why_this_order": "你当前的主要问题是概念混淆，不是代码细节。",
            },
        )
        citation = self._pick_citation(snapshot, preferred_bucket="learning-path")
        return ResourceCard(
            card_id=f"card_{uuid4().hex[:10]}",
            run_id=run_id,
            stage_id=stage_id,
            card_type="learning_path",
            title="当前学习路径",
            subtitle="这条路径会说明你现在应该先学什么，以及为什么按这个顺序推进。",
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
        error_code = self._classify_error_code(message)
        return ResourceCard(
            card_id=f"card_{uuid4().hex[:10]}",
            run_id=run_id,
            stage_id=stage_id,
            card_type="learning_path",
            title="当前学习路径",
            subtitle="这条路径会说明你现在应该先学什么，以及为什么按这个顺序推进。",
            slot_key=f"{stage_id}:learning_path",
            status="failed",
            priority="structural",
            default_expanded=False,
            retryable=False,
            error={
                "code": error_code,
                "message": message,
                "recover_hint": "请在当前稳定卡槽中重新组装学习路径。",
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
        error_code = self._classify_error_code(message)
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
                "recover_hint": "请在当前稳定卡槽中重新生成这张卡片。",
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
            "reason": f"该内容依据知识检索快照中的 {preferred_bucket} 分桶结果生成。",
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
        topic_text = "、".join(weak_topics[:2]) if weak_topics else "当前薄弱知识点"
        if slot.card_type == "concept_explainer":
            return {
                "body_type": "concept_explainer_body",
                "diagnosis": {
                    "weak_point_summary": f"你正在把 {topic_text} 相关的遍历与搜索概念混在一起。",
                    "why_this_happens": "你记住了术语，但访问顺序、数据结构和适用场景还没有真正连成一体。",
                },
                "core_explanation": {
                    "headline": "先分清按层扩展，再分清沿路径深入",
                    "paragraphs": [
                        "BFS 更像一层一层向外扩展，通常依赖队列推进。",
                        "DFS 更像先沿一条路径不断深入，之后再逐步回退。",
                    ],
                },
                "key_points": [
                    "BFS 更强调按层推进",
                    "DFS 更强调先深入再回退",
                    "树的遍历还取决于访问动作放在递归的什么位置",
                ],
                "common_traps": [
                    "把左右孩子的访问顺序误当成按层顺序",
                    "把 DFS 和递归模板机械地当成完全相同的行为",
                ],
                "mini_example": {
                    "prompt": "为什么层序遍历比先序遍历更接近 BFS？",
                    "answer": "因为它是一层一层向外扩展，通常也更依赖队列。",
                },
                "next_bridge": "接下来把这些概念带进练习里，看看你能否在压力下稳定地区分它们。",
            }
        if slot.card_type == "knowledge_map":
            return {
                "body_type": "knowledge_map_body",
                "map_title": "遍历与搜索关系图",
                "map_mode": "concept_graph",
                "nodes": [
                    {"id": "bfs", "label": "BFS", "kind": "method"},
                    {"id": "dfs", "label": "DFS", "kind": "method"},
                    {"id": "level_order", "label": "层序遍历", "kind": "concept"},
                    {"id": "preorder", "label": "先序遍历", "kind": "concept"},
                ],
                "edges": [
                    {"from": "level_order", "to": "bfs", "label": "更接近"},
                    {"from": "preorder", "to": "dfs", "label": "更接近"},
                ],
                "focus_nodes": ["bfs", "dfs", "level_order", "preorder"],
                "reading_hint": "重点看按层扩展和沿路径深入之间的差别。",
            }
        if slot.card_type == "practice_set":
            return {
                "body_type": "practice_set_body",
                "goal": "用尽量小的一组练习，快速检查你是否已经分清按层扩展和沿路径深入。",
                "difficulty": "foundation",
                "questions": [
                    {
                        "question_id": "q_bfs_001",
                        "type": "single_answer",
                        "prompt": "在无权图里，哪一种更适合找最少边数的路径？",
                        "options": ["BFS", "DFS"],
                        "answer": "BFS",
                        "hint": "想想哪一种方法天然是一层一层推进。",
                    },
                    {
                        "question_id": "q_dfs_002",
                        "type": "short_answer",
                        "prompt": "如果你希望先沿着一条路径尽可能深入，再回退探索其他分支，为什么 DFS 更合适？",
                        "hint": "试着结合递归或显式栈来解释。",
                    },
                ],
                "success_criteria": "你能同时说明所用数据结构，以及两种方法在访问顺序上的区别。",
                "next_bridge": "答完以后回到讲解卡，再看看你的解释是否和核心概念一致。",
            }
        if slot.card_type == "code_demo":
            return {
                "body_type": "code_demo_body",
                "language": "cpp",
                "scenario": "用最小递归模板说明先序遍历。",
                "snippet": "void preorder(TreeNode* root) {\n  if (!root) return;\n  visit(root);\n  preorder(root->left);\n  preorder(root->right);\n}",
                "line_notes": [{"line_ref": "visit(root);", "note": "这一行决定了当前遍历顺序是先序，而不是中序或后序。"}],
                "implementation_focus": ["先写终止条件", "先访问再递归下降", "明确左右子树访问顺序"],
                "common_bug": "如果把 visit 放到两次递归之间，逻辑就会变成中序遍历。",
                "next_bridge": "看完代码以后，回到练习卡，用自己的话解释这种访问顺序。",
            }
        if slot.card_type == "extension_reading":
            return {
                "body_type": "extension_reading_body",
                "reading_items": [
                    {"title": "比较 BFS 与 DFS 的题型策略", "why_it_matters": "帮助你把概念差异延伸到做题选择上。"},
                    {"title": "结合代码轨迹复盘树的遍历模式", "why_it_matters": "加强从概念到实现的迁移。"},
                ],
            }
        if slot.card_type == "project_brief":
            return {
                "body_type": "project_brief_body",
                "project_title": f"围绕 {topic_text} 做一个小型学习演示",
                "goal": "用一个小型实现任务把概念、遍历策略和调试习惯串起来。",
                "deliverables": ["画出主要数据结构", "实现一种遍历或搜索过程", "解释为什么选择队列、栈或递归"],
            }
        return {
            "body_type": "media_asset_body",
            "format": "storyboard",
            "scenes": [
                {"scene": 1, "visual": "展示一棵树按层逐步展开", "narration": "说明为什么 BFS 给人的感觉像按层向外扫开。"},
                {"scene": 2, "visual": "展示一条路径先深入再回退", "narration": "对比 DFS 更像沿单一路径持续探索。"},
            ],
        }

    @staticmethod
    def _classify_error_code(message: str) -> str:
        lowered = message.lower()
        validation_markers = ("validation", "field required", "type=", "input should", "missing")
        if any(marker in lowered for marker in validation_markers):
            return "card_validation_failed"
        return "card_generation_failed"
