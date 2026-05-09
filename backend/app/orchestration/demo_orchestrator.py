from __future__ import annotations

import asyncio
from datetime import datetime, timezone
from uuid import uuid4

from app.domain.models import ResourceCard


UTC = timezone.utc


class DemoRunOrchestrator:
    def __init__(self, run_repository, event_repository) -> None:
        self._run_repository = run_repository
        self._event_repository = event_repository

    async def advance_run(self, run_id: str) -> None:
        run = self._get_active_run(run_id)
        if run is None:
            return

        stage_id = run.current_stage

        now = datetime.now(UTC).isoformat()
        run.status = "streaming"
        run.updated_at = now
        run.append_sidebar_event("已识别薄弱点")
        self._run_repository.save(run)
        self._append_event(run_id, "run_status", "system", {"status": "streaming", "current_stage": stage_id, "message": "正在为你整理学习内容"}, now)
        await asyncio.sleep(0.35)

        run = self._get_active_run(run_id)
        if run is None:
            return
        now = datetime.now(UTC).isoformat()
        run.updated_at = now
        run.append_sidebar_event("已完成学习画像")
        self._run_repository.save(run)
        self._append_event(
            run_id,
            "profile_ready",
            "profile_stage",
            {
                "message": "已识别你的当前薄弱点",
                "learner_profile": run.learner_profile,
            },
            now,
        )
        await asyncio.sleep(0.35)

        run = self._get_active_run(run_id)
        if run is None:
            return
        now = datetime.now(UTC).isoformat()
        run.retrieval_snapshot_summary = {
            "snapshot_id": f"snapshot_{uuid4().hex[:10]}",
            "knowledge_version": "2026-05-09.1",
            "unit_count": 12,
        }
        run.updated_at = now
        run.append_sidebar_event("已冻结知识快照")
        self._run_repository.save(run)
        self._append_event(
            run_id,
            "snapshot_frozen",
            "retrieval_stage",
            {
                "message": "已锁定本次学习包的知识依据",
                "snapshot_id": run.retrieval_snapshot_summary["snapshot_id"],
                "knowledge_version": run.retrieval_snapshot_summary["knowledge_version"],
                "unit_count": run.retrieval_snapshot_summary["unit_count"],
            },
            now,
        )
        await asyncio.sleep(0.35)

        run = self._get_active_run(run_id)
        if run is None:
            return
        now = datetime.now(UTC).isoformat()
        run.learning_path = {
            "path_title": "先分清遍历与搜索，再用练习和代码钉住实现",
            "estimated_total_time": "18 分钟",
            "current_stage_index": 1,
            "stages": [
                {
                    "stage_id": stage_id,
                    "label": "理解核心差异",
                    "status": "current",
                    "goal": "先分清遍历与搜索的本质区别",
                },
                {
                    "stage_id": "stage_2_practice",
                    "label": "做题验证",
                    "status": "upcoming",
                    "goal": "通过小题确认你真的不再混淆",
                },
            ],
        }
        run.updated_at = now
        run.append_sidebar_event("已生成第一阶段学习骨架")
        self._run_repository.save(run)
        self._append_event(
            run_id,
            "path_ready",
            "planning_stage",
            {
                "message": "学习路径已生成",
                "learning_path": run.learning_path,
            },
            now,
        )
        await asyncio.sleep(0.35)

        run = self._get_active_run(run_id)
        if run is None:
            return
        explainer_card = ResourceCard(
            card_id=f"card_{uuid4().hex[:10]}",
            run_id=run_id,
            stage_id=stage_id,
            card_type="concept_explainer",
            title="先搞清楚树和图为什么会混",
            subtitle="这一阶段先建立遍历与搜索的认知骨架",
            status="ready",
            priority="primary",
            default_expanded=True,
            retryable=True,
            summary_tags=["树", "图", "BFS", "DFS"],
            citations=[
                {
                    "unit_id": "graph-bfs-vs-dfs-concept-v1",
                    "version": "2026-05-09.1",
                    "label": "BFS 与 DFS 的核心区别",
                    "reason": "用于解释搜索策略为什么会混淆",
                }
            ],
            source_snapshot_ids=[run.retrieval_snapshot_summary["snapshot_id"]],
            actions=[
                {
                    "action_id": "regenerate-card",
                    "label": "补全这部分学习包",
                    "kind": "regenerate_card",
                }
            ],
            body={
                "body_type": "concept_explainer_body",
                "diagnosis": {
                    "weak_point_summary": "你当前最容易把树的遍历方式和图的搜索方式混在一起。",
                    "why_this_happens": "你记住了部分术语，但还没有把访问顺序、数据结构和场景用途真正连起来。",
                },
                "core_explanation": {
                    "headline": "先分清“按层扩展”和“沿路径深入”",
                    "paragraphs": [
                        "层序遍历和 BFS 都偏向按层推进，常依赖队列。",
                        "前序遍历和 DFS 都更像沿路径深入，但它们处理对象和访问时机并不完全一样。",
                    ],
                },
                "key_points": [
                    "BFS 更强调逐层扩展",
                    "DFS 更强调先深入再回退",
                    "树遍历还要看 visit 的位置",
                ],
                "common_traps": [
                    "把根左右误当成按层访问",
                    "把 DFS 和递归模板死记成同一种行为",
                ],
                "mini_example": {
                    "prompt": "为什么层序遍历更像 BFS，而不是前序遍历？",
                    "answer": "因为它按层推进，通常依赖队列，而不是先深入子树。",
                },
                "next_bridge": "接下来先看知识关系，再做一题确认你真的分清了。",
            },
        )

        practice_card = ResourceCard(
            card_id=f"card_{uuid4().hex[:10]}",
            run_id=run_id,
            stage_id=stage_id,
            card_type="practice_set",
            title="先做 2 道题，确认你真的分清了 BFS 和 DFS",
            subtitle="这一阶段把刚刚建立的差异判断落实成动作",
            status="ready",
            priority="action",
            default_expanded=True,
            retryable=True,
            summary_tags=["练习", "BFS", "DFS"],
            citations=[
                {
                    "unit_id": "graph-bfs-concept-v1",
                    "version": "2026-05-09.1",
                    "label": "图的广度优先搜索 BFS",
                    "reason": "用于设计逐层扩展相关练习",
                },
                {
                    "unit_id": "graph-dfs-concept-v1",
                    "version": "2026-05-09.1",
                    "label": "图的深度优先搜索 DFS",
                    "reason": "用于设计先深入后回退相关练习",
                },
            ],
            source_snapshot_ids=[run.retrieval_snapshot_summary["snapshot_id"]],
            actions=[
                {
                    "action_id": "regenerate-card",
                    "label": "补全这部分学习包",
                    "kind": "regenerate_card",
                }
            ],
            body={
                "body_type": "practice_set_body",
                "goal": "用最小练习先验证你能不能把“按层扩展”和“沿路径深入”分开。",
                "difficulty": "foundation",
                "questions": [
                    {
                        "question_id": "q_bfs_001",
                        "type": "single_answer",
                        "prompt": "无权图中，要求最少步数时通常优先选 BFS 还是 DFS？",
                        "options": ["BFS", "DFS"],
                        "answer": "BFS",
                        "hint": "想一想哪个方法天然按层推进。",
                    },
                    {
                        "question_id": "q_dfs_002",
                        "type": "short_answer",
                        "prompt": "为什么 DFS 更适合做“先一路深入，再回退”的搜索？",
                        "hint": "从递归或显式栈的角度回答。",
                    },
                ],
                "success_criteria": "你能同时说清“使用什么数据结构”和“搜索顺序有什么差异”。",
                "next_bridge": "做完后再回看讲解卡里的关键点，确认你的判断理由一致。",
            },
        )

        run.set_cards_for_stage(stage_id, [explainer_card, practice_card])
        run.updated_at = now
        self._run_repository.save(run)
        self._append_event(
            run_id,
            "card_ready",
            "card_generation_stage",
            {
                "stage_id": stage_id,
                "card": explainer_card.to_dict(),
            },
            now,
        )
        self._append_event(
            run_id,
            "card_ready",
            "card_generation_stage",
            {
                "stage_id": stage_id,
                "card": practice_card.to_dict(),
            },
            now,
        )
        await asyncio.sleep(0.2)

        run = self._get_active_run(run_id)
        if run is None:
            return
        now = datetime.now(UTC).isoformat()
        run.status = "completed"
        run.updated_at = now
        run.append_sidebar_event("整份学习包已准备好")
        self._run_repository.save(run)
        self._append_event(
            run_id,
            "run_completed",
            "system",
            {
                "message": "整份学习包已准备好",
                "status": "completed",
            },
            now,
        )

    def _append_event(self, run_id: str, event_type: str, stage: str, payload: dict, created_at: str) -> None:
        self._event_repository.append(
            {
                "event_id": f"evt_{uuid4().hex[:12]}",
                "run_id": run_id,
                "event_type": event_type,
                "stage": stage,
                "payload": payload,
                "created_at": created_at,
            }
        )

    def _get_active_run(self, run_id: str):
        run = self._run_repository.get_model_by_run_id(run_id)
        if run is None:
            return None
        if run.status in {"cancelled", "cancelling"}:
            return None
        if run.cancel_state == "cancelled":
            return None
        return run
