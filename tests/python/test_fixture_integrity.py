"""Fixture-fact validation regressions. All network/session calls are mocked."""
import contextlib
import copy
import io
import unittest
from unittest.mock import patch

import fpl_fetcher


TEAMS = {
    1: {"short_name": "ARS", "logo": "https://example.test/ars.png"},
    7: {"short_name": "LIV", "logo": "https://example.test/liv.png"},
}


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


def valid_history():
    return {
        "history": [{
            "fixture": 21, "round": 1, "opponent_team": 1, "was_home": True,
            "kickoff_time": "2026-08-15T12:00:00Z", "minutes": 90,
            "total_points": 0, "goals_scored": 0, "assists": 0,
            "clean_sheets": 0, "expected_goals": "0.0", "expected_assists": "0.0",
            "expected_goal_involvements": "0.0", "influence": "0.0",
            "creativity": "0.0", "threat": "0.0", "ict_index": "0.0",
            "bps": 0, "bonus": 0, "saves": 0, "defensive_contribution": 0,
        }],
        "fixtures": [{
            "id": 90, "event": 3, "finished": False, "is_home": True,
            "difficulty": 2, "team_h": 1, "team_a": 7,
        }],
    }


class FixtureFactTests(unittest.TestCase):
    def test_valid_home_and_away_fixtures_keep_existing_output(self):
        home = fpl_fetcher.build_fixture_record(valid_history()["fixtures"][0], TEAMS)
        self.assertEqual(home, {
            "fixture_id": 90, "gw": 3, "opponent_id": 7, "opponent": "LIV",
            "opponent_logo": "https://example.test/liv.png", "difficulty": 2,
            "is_home": True,
        })
        away = fpl_fetcher.build_fixture_record({
            "id": 91, "event": 4, "finished": False, "is_home": False,
            "difficulty": 4, "team_h": 1, "team_a": 7,
        }, TEAMS)
        self.assertEqual(away["opponent_id"], 1)
        self.assertEqual(away["opponent"], "ARS")
        self.assertFalse(away["is_home"])

    def test_missing_or_wrong_type_venue_and_difficulty_are_rejected(self):
        for field, values in (
            ("is_home", (None, "true", 1, [])),
            ("difficulty", (None, "3", True, 0, 6, 3.5)),
        ):
            for value in values:
                fixture = valid_history()["fixtures"][0]
                fixture[field] = value
                with self.subTest(field=field, value=value):
                    with self.assertRaises(ValueError):
                        fpl_fetcher.build_fixture_record(fixture, TEAMS)
            fixture = valid_history()["fixtures"][0]
            del fixture[field]
            with self.subTest(missing=field):
                with self.assertRaises(ValueError):
                    fpl_fetcher.build_fixture_record(fixture, TEAMS)

    def test_invalid_fixture_identity_or_team_ids_are_rejected(self):
        for field, values in (
            ("id", (None, 0, -1, True, "90")),
            ("event", (None, 0, -1, True, "3")),
            ("team_h", (None, 0, -1, True, "1")),
            ("team_a", (None, 0, -1, True, "7")),
        ):
            for value in values:
                fixture = valid_history()["fixtures"][0]
                fixture[field] = value
                with self.subTest(field=field, value=value):
                    with self.assertRaises(ValueError):
                        fpl_fetcher.build_fixture_record(fixture, TEAMS)

    def test_same_home_and_away_team_is_rejected(self):
        fixture = valid_history()["fixtures"][0]
        fixture["team_a"] = 1
        with self.assertRaises(ValueError):
            fpl_fetcher.build_fixture_record(fixture, TEAMS)

    def run_candidate(self, history):
        with patch("fpl_fetcher.requests.Session"), patch(
            "fpl_fetcher.fetch_json", side_effect=[valid_bootstrap(), history]
        ), patch("fpl_fetcher.time.sleep"), patch(
            "fpl_fetcher.write_json_atomically"
        ) as writer, contextlib.redirect_stdout(io.StringIO()):
            fpl_fetcher.get_fpl_data()
            writer.assert_called_once()
            return writer.call_args.args[0]

    def test_missing_fixtures_collection_fails_before_write(self):
        history = valid_history()
        del history["fixtures"]
        with patch("fpl_fetcher.requests.Session"), patch(
            "fpl_fetcher.fetch_json", side_effect=[valid_bootstrap(), history]
        ), patch("fpl_fetcher.time.sleep"), patch(
            "fpl_fetcher.write_json_atomically"
        ) as writer, contextlib.redirect_stdout(io.StringIO()):
            with self.assertRaisesRegex(RuntimeError, "fixtures"):
                fpl_fetcher.get_fpl_data()
            writer.assert_not_called()

    def test_upcoming_fixture_missing_venue_or_difficulty_fails_before_write(self):
        for field in ("is_home", "difficulty"):
            history = valid_history()
            del history["fixtures"][0][field]
            with patch("fpl_fetcher.requests.Session"), patch(
                "fpl_fetcher.fetch_json", side_effect=[valid_bootstrap(), history]
            ), patch("fpl_fetcher.time.sleep"), patch(
                "fpl_fetcher.write_json_atomically"
            ) as writer, contextlib.redirect_stdout(io.StringIO()):
                with self.assertRaisesRegex(RuntimeError, "Failed to process eligible player"):
                    fpl_fetcher.get_fpl_data()
                writer.assert_not_called()

    def test_empty_fixtures_list_remains_valid(self):
        history = valid_history()
        history["fixtures"] = []
        result = self.run_candidate(history)
        self.assertEqual(result["players"][0]["fixtures"], [])


if __name__ == "__main__":
    unittest.main()
