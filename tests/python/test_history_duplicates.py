"""Duplicate-history fixture ID regressions. All network/session calls are mocked."""
import contextlib
import copy
import io
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import fpl_fetcher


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
            "selected_by_percent": "0.0", "cost_change_event": 0,
            "cost_change_start": 0, "transfers_in_event": 0,
            "transfers_out_event": 0, "goals_scored": 0, "assists": 0,
            "clean_sheets": 0, "total_points": 0, "points_per_game": "0.0",
            "form": "0.0", "expected_goals": "0.0", "expected_assists": "0.0",
            "expected_goal_involvements": "0.0", "influence": "0.0",
            "creativity": "0.0", "threat": "0.0", "ict_index": "0.0",
            "bps": 0, "bonus": 0, "saves": 0, "defensive_contribution": 0,
        }],
    }


def history_row(fixture=21, round_number=1):
    return {
        "fixture": fixture, "round": round_number, "opponent_team": 1,
        "was_home": True, "kickoff_time": "2026-08-15T12:00:00Z",
        "minutes": 90, "total_points": 5, "goals_scored": 0, "assists": 0,
        "clean_sheets": 0, "expected_goals": "0.0", "expected_assists": "0.0",
        "expected_goal_involvements": "0.0", "influence": "0.0",
        "creativity": "0.0", "threat": "0.0", "ict_index": "0.0",
        "bps": 0, "bonus": 0, "saves": 0, "defensive_contribution": 0,
    }


def valid_history():
    return {"history": [history_row()], "fixtures": []}


class HistoryDuplicateTests(unittest.TestCase):
    def run_candidate(self, history):
        with patch("fpl_fetcher.requests.Session"), patch(
            "fpl_fetcher.fetch_json", side_effect=[valid_bootstrap(), history]
        ), patch("fpl_fetcher.time.sleep"), patch(
            "fpl_fetcher.write_json_atomically"
        ) as writer, contextlib.redirect_stdout(io.StringIO()):
            fpl_fetcher.get_fpl_data()
            writer.assert_called_once()
            return writer.call_args.args[0]

    def test_duplicate_fixture_id_is_rejected_before_write(self):
        history = valid_history()
        history["history"].append(copy.deepcopy(history["history"][0]))
        with patch("fpl_fetcher.requests.Session"), patch(
            "fpl_fetcher.fetch_json", side_effect=[valid_bootstrap(), history]
        ), patch("fpl_fetcher.time.sleep"), patch(
            "fpl_fetcher.write_json_atomically"
        ) as writer, contextlib.redirect_stdout(io.StringIO()):
            with self.assertRaisesRegex(RuntimeError, "duplicate fixture ID"):
                fpl_fetcher.get_fpl_data()
            writer.assert_not_called()

    def test_two_different_fixture_ids_in_same_round_are_valid_double_gameweek(self):
        history = valid_history()
        history["history"].append(history_row(fixture=22, round_number=1))
        result = self.run_candidate(history)
        player = result["players"][0]
        self.assertEqual(player["last_5_minutes"], 180)
        self.assertEqual(player["last_5_points"], 10)
        self.assertEqual(len(player["match_history"]), 2)

    def test_missing_or_invalid_fixture_ids_are_rejected(self):
        for value in (None, 0, -1, True, "21", 21.5):
            history = valid_history()
            history["history"][0]["fixture"] = value
            with self.subTest(value=value):
                with patch("fpl_fetcher.requests.Session"), patch(
                    "fpl_fetcher.fetch_json", side_effect=[valid_bootstrap(), history]
                ), patch("fpl_fetcher.time.sleep"), patch(
                    "fpl_fetcher.write_json_atomically"
                ) as writer, contextlib.redirect_stdout(io.StringIO()):
                    with self.assertRaisesRegex(RuntimeError, "valid fixture ID"):
                        fpl_fetcher.get_fpl_data()
                    writer.assert_not_called()

    def test_duplicate_fixture_id_preserves_last_good_file_bytes(self):
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder) / "players.json"
            previous = b'{"known_good_synthetic_snapshot": true}\n'
            target.write_bytes(previous)
            history = valid_history()
            history["history"].append(copy.deepcopy(history["history"][0]))
            atomic_writer = fpl_fetcher.write_json_atomically
            with patch("fpl_fetcher.requests.Session"), patch(
                "fpl_fetcher.fetch_json", side_effect=[valid_bootstrap(), history]
            ), patch("fpl_fetcher.time.sleep"), patch(
                "fpl_fetcher.write_json_atomically",
                side_effect=lambda candidate, _path: atomic_writer(candidate, target),
            ), contextlib.redirect_stdout(io.StringIO()):
                with self.assertRaisesRegex(RuntimeError, "duplicate fixture ID"):
                    fpl_fetcher.get_fpl_data()
            self.assertEqual(target.read_bytes(), previous)
            self.assertFalse(target.with_suffix(".json.tmp").exists())


if __name__ == "__main__":
    unittest.main()
