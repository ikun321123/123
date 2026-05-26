from __future__ import annotations

import re

from app.domain import learner_profile_value, validate_schema_payload
from app.domain.models import RetrievalSnapshot
from app.integrations.retrieval_client import ensure_snapshot_has_grounding


class PlanningAgentClient:
    def __init__(self, *, llm_client=None) -> None:
        self._llm_client = llm_client

    async def build_learning_path(
        self,
        *,
        learner_profile: dict[str, object],
        snapshot: RetrievalSnapshot,
        current_stage: str,
    ) -> dict[str, object]:
        grounded_snapshot = ensure_snapshot_has_grounding(snapshot)
        if self._llm_client is None:
            return self._build_deterministic_learning_path(
                learner_profile=learner_profile,
                snapshot=grounded_snapshot,
                current_stage=current_stage,
            )

        learning_path = await self._llm_client.generate_structured_json(
            task_type="planning_task",
            system_prompt=(
                "请只基于冻结的检索快照生成学习路径。"
                "返回值必须是且只能是一个符合 learning_path schema 的合法 JSON 对象。"
                "所有面向学习者的自然语言内容必须使用简体中文，禁止输出英文句子、英文标题或英文说明。"
                "顶层 JSON 对象必须直接包含这些字段："
                "\"path_title\": string, "
                "\"estimated_total_time\": string, "
                "\"current_stage_index\": integer, "
                "\"stages\": array of objects。"
                "\"stages\" 数组中的每个对象必须且只能包含这些字段："
                "\"stage_id\": string, "
                "\"label\": string, "
                "\"status\": string, "
                "\"goal\": string。"
                "不要包含 \"stage_title\"、\"stage_description\"、\"estimated_time\"、\"unit_ids\"、\"resource_styles\" 等替代字段或额外字段。"
                "不要把结果包在顶层 \"learning_path\" 字段里。"
                "不要使用 markdown 代码块。"
                "不要输出解释、前言或结尾补充。"
                "JSON 的 key 和字符串值都使用双引号。"
                "请给出一个可执行的当前阶段，以及一个清晰的下一阶段。"
            ),
            task_context={
                "learner_profile": learner_profile,
                "current_stage": current_stage,
            },
            grounding_payload=grounded_snapshot.to_dict(),
            schema_name="learning_path",
        )
        normalized_learning_path = validate_schema_payload("learning_path", learning_path)
        if self._contains_english_visible_copy(normalized_learning_path):
            return self._build_deterministic_learning_path(
                learner_profile=learner_profile,
                snapshot=grounded_snapshot,
                current_stage=current_stage,
            )
        return normalized_learning_path

    def _build_deterministic_learning_path(
        self,
        *,
        learner_profile: dict[str, object],
        snapshot: RetrievalSnapshot,
        current_stage: str,
    ) -> dict[str, object]:
        weak_topics = [
            str(topic)
            for topic in learner_profile_value(learner_profile, "weak_topics", [])
        ]
        topic_text = " / ".join(weak_topics[:3]) if weak_topics else "核心主题"
        unit_count = snapshot.unit_count
        duration = max(12, unit_count * 4)
        return validate_schema_payload(
            "learning_path",
            {
                "path_title": f"先理清 {topic_text}，再用练习和代码巩固",
                "estimated_total_time": f"约 {duration} 分钟",
                "current_stage_index": 1,
                "stages": [
                    {
                        "stage_id": current_stage,
                        "label": "先理清核心区别",
                        "status": "current",
                        "goal": f"先把 {topic_text} 里的关键概念和使用场景区分清楚。",
                    },
                    {
                        "stage_id": "stage_2_practice",
                        "label": "再练习并验证理解",
                        "status": "upcoming",
                        "goal": "用短练习检查自己是否已经能稳定判断概念差异。",
                    },
                ],
            },
        )

    def _contains_english_visible_copy(self, learning_path: dict[str, object]) -> bool:
        visible_texts = [
            str(learning_path.get("path_title", "")),
            str(learning_path.get("estimated_total_time", "")),
        ]
        stages = learning_path.get("stages", [])
        if isinstance(stages, list):
            for stage in stages:
                if not isinstance(stage, dict):
                    continue
                visible_texts.append(str(stage.get("label", "")))
                visible_texts.append(str(stage.get("goal", "")))

        return any(re.search(r"[A-Za-z]{3,}", text) for text in visible_texts)
