from __future__ import annotations

import asyncio
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tests.fixture_loader import load_fixture
from app.domain.models import RetrievalSnapshot
from app.integrations.generation_agent_client import GenerationAgentClient


class _RecordingLlmClient:
    def __init__(self, responses: dict[str, dict[str, object]] | None = None, failures: dict[str, Exception] | None = None) -> None:
        self.responses = responses or {}
        self.failures = failures or {}
        self.calls: list[dict[str, object]] = []

    async def generate_structured_json(
        self,
        *,
        task_type: str,
        system_prompt: str,
        task_context: dict[str, object],
        grounding_payload: dict[str, object],
        schema_name: str,
    ) -> dict[str, object]:
        self.calls.append(
            {
                "task_type": task_type,
                "system_prompt": system_prompt,
                "task_context": task_context,
                "grounding_payload": grounding_payload,
                "schema_name": schema_name,
            }
        )
        if schema_name in self.failures:
            raise self.failures[schema_name]
        return dict(self.responses[schema_name])


class TestGenerationAgentClient(unittest.TestCase):
    def setUp(self) -> None:
        self.snapshot = RetrievalSnapshot.from_mapping(
            load_fixture("retrieval_snapshots", "create_run_snapshot.json")
        )
        self.learning_path = load_fixture("model_outputs", "learning_path_valid.json")

    def test_generation_agent_uses_injected_llm_client_for_non_learning_path_core_bodies(self) -> None:
        llm_client = _RecordingLlmClient(
            responses={
                "concept_explainer_body": {
                    **load_fixture("model_outputs", "concept_explainer_valid.json"),
                },
                "knowledge_map_body": {
                    **load_fixture("model_outputs", "knowledge_map_valid.json"),
                },
                "practice_set_body": {
                    **load_fixture("model_outputs", "practice_set_valid.json"),
                },
                "code_demo_body": {
                    **load_fixture("model_outputs", "code_demo_valid.json"),
                },
            }
        )
        client = GenerationAgentClient(llm_client=llm_client)

        generated_cards = asyncio.run(
            client.generate_stage_cards(
                run_id="run_001",
                stage_id="stage_1_foundation",
                learner_profile={"weak_topics": ["tree", "graph"]},
                snapshot=self.snapshot,
                learning_path=self.learning_path,
            )
        )

        self.assertEqual(len(llm_client.calls), 4)
        self.assertEqual({call["schema_name"] for call in llm_client.calls}, {"concept_explainer_body", "knowledge_map_body", "practice_set_body", "code_demo_body"})
        self.assertEqual(generated_cards[0].card_type, "learning_path")
        self.assertEqual(generated_cards[0].body["path_title"], self.learning_path["path_title"])

    def test_generation_agent_returns_failed_placeholder_when_body_validation_fails(self) -> None:
        llm_client = _RecordingLlmClient(
            responses={
                "concept_explainer_body": {
                    **load_fixture("model_outputs", "concept_explainer_valid.json"),
                },
                "knowledge_map_body": {
                    **load_fixture("model_outputs", "knowledge_map_failed.json"),
                },
                "practice_set_body": {
                    **load_fixture("model_outputs", "practice_set_valid.json"),
                },
                "code_demo_body": {
                    **load_fixture("model_outputs", "code_demo_valid.json"),
                },
            }
        )
        client = GenerationAgentClient(llm_client=llm_client)

        generated_cards = asyncio.run(
            client.generate_stage_cards(
                run_id="run_001",
                stage_id="stage_1_foundation",
                learner_profile={"weak_topics": ["tree", "graph"]},
                snapshot=self.snapshot,
                learning_path=self.learning_path,
            )
        )

        knowledge_map = next(card for card in generated_cards if card.card_type == "knowledge_map")
        self.assertEqual(knowledge_map.slot_key, "stage_1_foundation:knowledge_map")
        self.assertEqual(knowledge_map.status, "failed")
        self.assertEqual(knowledge_map.error["code"], "card_validation_failed")
        self.assertFalse(knowledge_map.body)

    def test_generation_agent_returns_failed_learning_path_placeholder_when_learning_path_body_validation_fails(self) -> None:
        client = GenerationAgentClient()

        generated_cards = asyncio.run(
            client.generate_stage_cards(
                run_id="run_001",
                stage_id="stage_1_foundation",
                learner_profile={"weak_topics": ["tree", "graph"]},
                snapshot=self.snapshot,
                learning_path={
                    "path_title": "Broken path",
                    "estimated_total_time": "18 minutes",
                    "current_stage_index": 1,
                    # Missing required stages field so body validation should fail.
                },
            )
        )

        learning_path = next(card for card in generated_cards if card.card_type == "learning_path")
        self.assertEqual(learning_path.slot_key, "stage_1_foundation:learning_path")
        self.assertEqual(learning_path.status, "failed")
        self.assertEqual(learning_path.error["code"], "card_validation_failed")
        self.assertFalse(learning_path.body)

    def test_generation_agent_validates_successful_cards_before_emitting_ready_resource_cards(self) -> None:
        llm_client = _RecordingLlmClient(
            responses={
                "concept_explainer_body": {
                    **load_fixture("model_outputs", "concept_explainer_valid.json"),
                },
                "knowledge_map_body": {
                    **load_fixture("model_outputs", "knowledge_map_valid.json"),
                },
                "practice_set_body": {
                    **load_fixture("model_outputs", "practice_set_valid.json"),
                },
                "code_demo_body": {
                    **load_fixture("model_outputs", "code_demo_valid.json"),
                },
            }
        )
        client = GenerationAgentClient(llm_client=llm_client)

        generated_cards = asyncio.run(
            client.generate_stage_cards(
                run_id="run_001",
                stage_id="stage_1_foundation",
                learner_profile={"weak_topics": ["tree", "graph"]},
                snapshot=self.snapshot,
                learning_path=self.learning_path,
            )
        )

        successful_cards = [card for card in generated_cards if card.status == "ready"]
        self.assertTrue(successful_cards)
        for card in successful_cards:
            self.assertTrue(card.citations)
            self.assertTrue(card.source_snapshot_ids)
            self.assertIn("body_type", card.body)

    def test_generation_agent_deterministic_fallback_outputs_chinese_titles_and_body_copy(self) -> None:
        client = GenerationAgentClient()

        generated_cards = asyncio.run(
            client.generate_stage_cards(
                run_id="run_001",
                stage_id="stage_1_foundation",
                learner_profile={"weak_topics": ["树", "图"]},
                snapshot=self.snapshot,
                learning_path=self.learning_path,
            )
        )

        concept_card = next(card for card in generated_cards if card.card_type == "concept_explainer")
        learning_path_card = next(card for card in generated_cards if card.card_type == "learning_path")
        practice_card = next(card for card in generated_cards if card.card_type == "practice_set")

        self.assertEqual(learning_path_card.title, "当前学习路径")
        self.assertEqual(concept_card.title, "为什么树的遍历和图的搜索容易混淆")
        self.assertIn("你正在把", concept_card.body["diagnosis"]["weak_point_summary"])
        self.assertIn("按层", concept_card.body["core_explanation"]["headline"])
        self.assertIn("哪一种更适合找最少边数的路径", practice_card.body["questions"][0]["prompt"])

    def test_generation_agent_failed_cards_return_chinese_recover_hints_and_citation_reason(self) -> None:
        llm_client = _RecordingLlmClient(
            failures={"knowledge_map_body": RuntimeError("boom")}
        )
        client = GenerationAgentClient(llm_client=llm_client)

        generated_card = asyncio.run(
            client.generate_card_for_slot(
                run_id="run_001",
                stage_id="stage_1_foundation",
                learner_profile={"weak_topics": ["tree", "graph"]},
                snapshot=self.snapshot,
                learning_path=self.learning_path,
                card_type="knowledge_map",
            )
        )
        learning_path_card = asyncio.run(
            client.generate_card_for_slot(
                run_id="run_001",
                stage_id="stage_1_foundation",
                learner_profile={"weak_topics": ["tree", "graph"]},
                snapshot=self.snapshot,
                learning_path={},
                card_type="learning_path",
            )
        )

        self.assertEqual(generated_card.error["recover_hint"], "请在当前稳定卡槽中重新生成这张卡片。")
        self.assertEqual(learning_path_card.error["recover_hint"], "请在当前稳定卡槽中重新组装学习路径。")

        ready_card = asyncio.run(
            GenerationAgentClient().generate_card_for_slot(
                run_id="run_001",
                stage_id="stage_1_foundation",
                learner_profile={"weak_topics": ["tree", "graph"]},
                snapshot=self.snapshot,
                learning_path=self.learning_path,
                card_type="concept_explainer",
            )
        )
        self.assertIn("知识检索快照", ready_card.citations[0]["reason"])

    def test_generate_single_core_card_only_calls_target_schema(self) -> None:
        llm_client = _RecordingLlmClient(
            responses={
                "knowledge_map_body": {
                    **load_fixture("model_outputs", "knowledge_map_valid.json"),
                },
            }
        )
        client = GenerationAgentClient(llm_client=llm_client)

        generated_card = asyncio.run(
            client.generate_card_for_slot(
                run_id="run_001",
                stage_id="stage_1_foundation",
                learner_profile={"weak_topics": ["tree", "graph"]},
                snapshot=self.snapshot,
                learning_path=self.learning_path,
                card_type="knowledge_map",
            )
        )

        self.assertEqual(generated_card.card_type, "knowledge_map")
        self.assertEqual(len(llm_client.calls), 1)
        self.assertEqual(llm_client.calls[0]["schema_name"], "knowledge_map_body")

    def test_generate_single_learning_path_card_does_not_call_llm(self) -> None:
        llm_client = _RecordingLlmClient()
        client = GenerationAgentClient(llm_client=llm_client)

        generated_card = asyncio.run(
            client.generate_card_for_slot(
                run_id="run_001",
                stage_id="stage_1_foundation",
                learner_profile={"weak_topics": ["tree", "graph"]},
                snapshot=self.snapshot,
                learning_path=self.learning_path,
                card_type="learning_path",
            )
        )

        self.assertEqual(generated_card.card_type, "learning_path")
        self.assertEqual(llm_client.calls, [])

    def test_generation_agent_unwraps_schema_named_body_envelope(self) -> None:
        llm_client = _RecordingLlmClient(
            responses={
                "practice_set_body": {
                    "practice_set_body": load_fixture("model_outputs", "practice_set_valid.json"),
                },
            }
        )
        client = GenerationAgentClient(llm_client=llm_client)

        generated_card = asyncio.run(
            client.generate_card_for_slot(
                run_id="run_001",
                stage_id="stage_1_foundation",
                learner_profile={"weak_topics": ["tree", "graph"]},
                snapshot=self.snapshot,
                learning_path=self.learning_path,
                card_type="practice_set",
            )
        )

        self.assertEqual(generated_card.status, "ready")
        self.assertEqual(generated_card.body["body_type"], "practice_set_body")

    def test_generation_agent_unwraps_nested_answer_and_schema_envelopes(self) -> None:
        llm_client = _RecordingLlmClient(
            responses={
                "media_asset_body": {
                    "answer": {
                        "media_asset_body": load_fixture("model_outputs", "media_asset_valid.json"),
                    }
                },
            }
        )
        client = GenerationAgentClient(llm_client=llm_client)

        generated_card = asyncio.run(
            client.generate_card_for_slot(
                run_id="run_001",
                stage_id="stage_1_foundation",
                learner_profile={"weak_topics": ["tree", "graph"]},
                snapshot=self.snapshot,
                learning_path=self.learning_path,
                card_type="media_asset",
            )
        )

        self.assertEqual(generated_card.status, "ready")
        self.assertEqual(generated_card.body["body_type"], "media_asset_body")

    def test_generation_agent_prompt_requires_top_level_body_and_forbids_common_wrappers(self) -> None:
        llm_client = _RecordingLlmClient(
            responses={
                "project_brief_body": {
                    **load_fixture("model_outputs", "project_brief_valid.json"),
                },
            }
        )
        client = GenerationAgentClient(llm_client=llm_client)

        generated_card = asyncio.run(
            client.generate_card_for_slot(
                run_id="run_001",
                stage_id="stage_1_foundation",
                learner_profile={"weak_topics": ["tree", "graph"]},
                snapshot=self.snapshot,
                learning_path=self.learning_path,
                card_type="project_brief",
            )
        )

        self.assertEqual(generated_card.status, "ready")
        prompt = llm_client.calls[0]["system_prompt"]
        self.assertIn("返回值必须是且只能是一个已经符合目标 schema 的顶层 JSON 对象", prompt)
        self.assertIn('"body_type": "project_brief_body"', prompt)
        self.assertIn("不要把正文包在", prompt)
        self.assertIn('"answer"', prompt)
        self.assertIn('"schema_name"', prompt)
        self.assertIn('"card_type"', prompt)


if __name__ == "__main__":
    unittest.main()
