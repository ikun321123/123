from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.application.create_run_service import CreateRunCommand
from app.application.create_run_service import CreateRunService
from app.persistence.in_memory import InMemoryEventRepository, InMemoryRunRepository


class TestCreateRunLocalizedDefaults(unittest.TestCase):
    def test_create_run_uses_chinese_default_copy_without_garbled_text(self) -> None:
        service = CreateRunService(
            InMemoryRunRepository(),
            InMemoryEventRepository(),
        )

        result = service.execute(
            CreateRunCommand(
                user_input="我树和图很弱，想要一个期末复习学习任务。",
                goal_type="final-exam",
                time_budget="7_days",
                preferred_resource_style=["explanation"],
                course_scope=["tree", "graph"],
                idempotency_key="localized-defaults-001",
            )
        )

        stored = service._run_repository.get_by_run_id(result.run_id)  # type: ignore[attr-defined]
        self.assertIsNotNone(stored)
        assert stored is not None

        learning_path = stored["learning_path"]
        self.assertEqual(learning_path["path_title"], "学习路径生成中")
        self.assertEqual(learning_path["estimated_total_time"], "待估算")
        self.assertEqual(learning_path["stages"][0]["label"], "夯实核心概念")
        self.assertEqual(learning_path["stages"][0]["goal"], "等待系统生成个性化学习内容")
        self.assertEqual(stored["sidebar_summary"]["latest_key_events"], ["已创建学习任务"])


if __name__ == "__main__":
    unittest.main()
