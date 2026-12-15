"""Statistics validation regressions. All network/session calls are mocked."""
import contextlib
import io
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import fpl_fetcher


BOOTSTRAP_INTEGER_FIELDS = (
    "now_cost", "cost_change_event", "cost_change_start",
    "transfers_in_event", "transfers_out_event", "goals_scored", "assists",
    "clean_sheets", "total_points", "bps", "bonus", "saves",
    "defensive_contribution",
)
BOOTSTRAP_NUMERIC_FIELDS = (
    "selected_by_percent", "points_per_game", "form", "expected_goals",
    "expected_assists", "expected_goal_involvements", "influence",
    "creativity", "threat", "ict_index",
)
HISTORY_INTEGER_FIELDS = (
    "minutes", "total_points", "goals_scored", "assists", "clean_sheets",
    "bps", "bonus", "saves", "defensive_contribution",
)
HISTORY_NUMERIC_FIELDS = (
    "expected_goals", "expected_assists", "expected_goal_involvements",
    "influence", "creativity", "threat", "ict_index",
)


def valid_bootstrap():
    return {
        "teams": [{"id": 1, "short_name": "TST", "code": 1}],
        "events": [
            {"id": 1, "is_current": False, "is_next": False, "finished": True,
             "deadline_time": "2026-08-15T10:00:00Z"},
            {"id": 2, "is_current": True, "is_next": False, "finished": False,
             "deadline_time": "2026-08-22T10:00:00Z"},
        ],
        "elements": [{
            "id": 101, "web_name": "Synthetic", "team": 1, "element_type": 2,
            "minutes": 90, "now_cost": 50, "chance_of_playing_next_round": None,
            "selected_by_percent": "12.3", "cost_change_event": 0,
            "cost_change_start": 0, "transfers_in_event": 0,
            "transfers_out_event": 0, "goals_scored": 0, "assists": 0,
            "clean_sheets": 1, "total_points": 5, "points_per_game": "5.0",
            "form": "5.0", "expected_goals": "0.10", "expected_assists": "0.20",
            "expected_goal_involvements": "0.30", "influence": "10.0",
            "creativity": "11.0", "threat": "12.0", "ict_index": "3.3",
            "bps": 20, "bonus": 1, "saves": 0, "defensive_contribution": 4,
        }],
    }


def valid_history():
    return {
        "history": [{
            "fixture": 21, "round": 1, "opponent_team": 1, "was_home": True,
            "kickoff_time": "2026-08-15T12:00:00Z", "minutes": 90,
            "total_points": 5, "goals_scored": 0, "assists": 0,
            "clean_sheets": 1, "expected_goals": "0.10", "expected_assists": "0.20",
            "expected_goal_involvements": "0.30", "influence": "10.0",
            "creativity": "11.0", "threat": "12.0", "ict_index": "3.3",
            "bps": 20, "bonus": 1, "saves": 0, "defensive_contribution": 4,
        }],
        "fixtures": [],
    }


class StatisticsIntegrityTests(unittest.TestCase):
    def run_candidate(self, bootstrap, history):
        with patch("fpl_fetcher.requests.Session"), patch(
            "fpl_fetcher.fetch_json", side_effect=[bootstrap, history]
        ), patch("fpl_fetcher.time.sleep"), patch(
            "fpl_fetcher.write_json_atomically"
        ) as writer, contextlib.redirect_stdout(io.StringIO()):
            fpl_fetcher.get_fpl_data()
            writer.assert_called_once()
            return writer.call_args.args[0]

    def assert_bootstrap_rejected(self, bootstrap):
        with patch("fpl_fetcher.requests.Session"), patch(
            "fpl_fetcher.fetch_json", return_value=bootstrap
        ) as fetch, patch("fpl_fetcher.write_json_atomically") as writer, contextlib.redirect_stdout(io.StringIO()):
            with self.assertRaisesRegex(RuntimeError, "Invalid FPL bootstrap statistics"):
                fpl_fetcher.get_fpl_data()
            self.assertEqual(fetch.call_count, 1)
            writer.assert_not_called()

    def assert_history_rejected(self, history):
        with patch("fpl_fetcher.requests.Session"), patch(
            "fpl_fetcher.fetch_json", side_effect=[valid_bootstrap(), history]
        ), patch("fpl_fetcher.time.sleep"), patch(
            "fpl_fetcher.write_json_atomically"
        ) as writer, contextlib.redirect_stdout(io.StringIO()):
            with self.assertRaisesRegex(RuntimeError, "Invalid FPL history statistics"):
                fpl_fetcher.get_fpl_data()
            writer.assert_not_called()

    def test_missing_bootstrap_statistics_are_rejected_before_history_request(self):
        for field in BOOTSTRAP_INTEGER_FIELDS + BOOTSTRAP_NUMERIC_FIELDS:
            payload = valid_bootstrap()
            del payload["elements"][0][field]
            with self.subTest(field=field):
                self.assert_bootstrap_rejected(payload)

    def test_null_and_nonnumeric_bootstrap_statistics_are_rejected(self):
        for field in BOOTSTRAP_INTEGER_FIELDS + BOOTSTRAP_NUMERIC_FIELDS:
            for value in (None, "", "not-a-number", [], True):
                payload = valid_bootstrap()
                payload["elements"][0][field] = value
                with self.subTest(field=field, value=value):
                    self.assert_bootstrap_rejected(payload)

    def test_nonfinite_bootstrap_statistics_are_rejected(self):
        for field in BOOTSTRAP_NUMERIC_FIELDS:
            for value in ("NaN", "Infinity", "-Infinity", float("nan"), float("inf")):
                payload = valid_bootstrap()
                payload["elements"][0][field] = value
                with self.subTest(field=field, value=value):
                    self.assert_bootstrap_rejected(payload)

    def test_optional_chance_remains_nullable_or_missing_and_defaults_to_100(self):
        for change in ("null", "missing"):
            payload = valid_bootstrap()
            if change == "missing":
                del payload["elements"][0]["chance_of_playing_next_round"]
            result = self.run_candidate(payload, valid_history())
            self.assertEqual(result["players"][0]["status_pct"], 100)

    def test_missing_history_statistics_are_rejected_before_write(self):
        for field in HISTORY_INTEGER_FIELDS + HISTORY_NUMERIC_FIELDS:
            history = valid_history()
            del history["history"][0][field]
            with self.subTest(field=field):
                self.assert_history_rejected(history)

    def test_null_nonnumeric_and_nonfinite_history_statistics_are_rejected(self):
        for field in HISTORY_INTEGER_FIELDS + HISTORY_NUMERIC_FIELDS:
            for value in (None, "", "not-a-number", [], True, "NaN", "Infinity", float("nan"), float("inf")):
                history = valid_history()
                history["history"][0][field] = value
                with self.subTest(field=field, value=value):
                    self.assert_history_rejected(history)

    def test_genuine_zero_statistics_and_zero_minute_history_rows_are_preserved(self):
        bootstrap = valid_bootstrap()
        for field in BOOTSTRAP_INTEGER_FIELDS:
            bootstrap["elements"][0][field] = 0
        for field in BOOTSTRAP_NUMERIC_FIELDS:
            bootstrap["elements"][0][field] = "0.0"
        history = valid_history()
        for field in HISTORY_INTEGER_FIELDS + HISTORY_NUMERIC_FIELDS:
            history["history"][0][field] = 0
        history["history"][0]["minutes"] = 0
        result = self.run_candidate(bootstrap, history)
        player = result["players"][0]
        self.assertEqual(player["season_minutes"], 90)
        self.assertEqual(player["season_goals"], 0)
        self.assertEqual(player["last_5_minutes"], 0)
        self.assertEqual(player["last_5_points"], 0)
        self.assertEqual(player["last_5_xG"], 0)
        self.assertEqual(player["match_history"][0]["minutes"], 0)

    def test_strict_atomic_write_rejects_nonfinite_and_preserves_previous_file(self):
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder) / "players.json"
            previous = b'{"known_good": true}\n'
            target.write_bytes(previous)
            with self.assertRaises(ValueError):
                fpl_fetcher.write_json_atomically({"xG": float("nan")}, target)
            self.assertEqual(target.read_bytes(), previous)
            self.assertFalse(target.with_suffix(".json.tmp").exists())

    def test_missing_history_statistic_preserves_last_good_file_bytes(self):
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder) / "players.json"
            previous = b'{"known_good_synthetic_snapshot": true}\n'
            target.write_bytes(previous)
            history = valid_history()
            del history["history"][0]["expected_goals"]
            atomic_writer = fpl_fetcher.write_json_atomically
            with patch("fpl_fetcher.requests.Session"), patch(
                "fpl_fetcher.fetch_json", side_effect=[valid_bootstrap(), history]
            ), patch("fpl_fetcher.time.sleep"), patch(
                "fpl_fetcher.write_json_atomically",
                side_effect=lambda candidate, _path: atomic_writer(candidate, target),
            ), contextlib.redirect_stdout(io.StringIO()):
                with self.assertRaisesRegex(RuntimeError, "Invalid FPL history statistics"):
                    fpl_fetcher.get_fpl_data()
            self.assertEqual(target.read_bytes(), previous)
            self.assertFalse(target.with_suffix(".json.tmp").exists())


if __name__ == "__main__":
    unittest.main()
