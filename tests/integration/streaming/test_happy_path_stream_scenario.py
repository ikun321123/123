import json
import unittest
from pathlib import Path


TESTS_ROOT = Path(__file__).resolve().parents[2]
SCENARIO_PATH = TESTS_ROOT / "fixtures" / "scenarios" / "happy_path_tree_graph.json"


class HappyPathStreamScenarioSkeletonTest(unittest.TestCase):
    """Skeleton integration checks for the happy-path stream scenario.

    The current version verifies that the shared scenario manifest and SSE
    sample stay aligned. Replace or extend these assertions with live API and
    stream integration coverage once the backend stream endpoint exists.
    """

    def setUp(self) -> None:
        self.scenario = json.loads(SCENARIO_PATH.read_text(encoding="utf-8"))
        stream_path = Path(self.scenario["fixtures"]["sse_stream"])
        self.stream_path = TESTS_ROOT.parent / stream_path

    def test_stream_fixture_exists_and_contains_expected_event_order(self) -> None:
        self.assertTrue(self.stream_path.exists(), f"Missing stream fixture: {self.stream_path}")

        stream_events = []
        for line in self.stream_path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            stream_events.append(json.loads(line)["event"])

        self.assertEqual(stream_events, self.scenario["expected_event_sequence"])

    def test_stream_fixture_keeps_run_terminal_state_explicit(self) -> None:
        lines = [
            json.loads(line)
            for line in self.stream_path.read_text(encoding="utf-8").splitlines()
            if line.strip()
        ]

        self.assertEqual(lines[-1]["event"], "run_completed")
        self.assertEqual(lines[-1]["data"]["status"], "completed")


if __name__ == "__main__":
    unittest.main()
