import json
import unittest
from pathlib import Path


TESTS_ROOT = Path(__file__).resolve().parents[2]
SCENARIO_PATH = TESTS_ROOT / "fixtures" / "scenarios" / "happy_path_tree_graph.json"


class CreateRunContractSkeletonTest(unittest.TestCase):
    """Skeleton contract checks for POST /api/runs.

    These tests validate the sample contract fixture shape today and reserve a
    stable file for real response assertions once the API implementation lands.
    """

    def setUp(self) -> None:
        self.scenario = json.loads(SCENARIO_PATH.read_text(encoding="utf-8"))

    def test_create_run_request_fixture_matches_expected_fields(self) -> None:
        request = self.scenario["request"]

        self.assertEqual(
            set(request.keys()),
            {
                "user_input",
                "goal_type",
                "time_budget",
                "preferred_resource_style",
                "course_scope",
            },
        )
        self.assertIsInstance(request["preferred_resource_style"], list)
        self.assertIsInstance(request["course_scope"], list)

    def test_create_run_expected_lifecycle_is_explicit(self) -> None:
        expected_run = self.scenario["expected_run"]
        expected_events = self.scenario["expected_event_sequence"]

        self.assertEqual(expected_run["status"], "completed")
        self.assertIn("run_status", expected_events)
        self.assertEqual(expected_events[-1], "run_completed")


if __name__ == "__main__":
    unittest.main()
