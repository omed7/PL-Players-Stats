# Feature Specification — Validate FPL statistics before aggregation and saving

**Status:** Implemented; local tests and source compatibility verified; PR/CI pending

**Owner:** omed7

**Date:** 2026-10-28

**Related PR:** Branch `fix/validate-fpl-statistics`, targeting main after PR90.

## 1. Outcome

A missing, null, nonnumeric or nonfinite statistic must not silently become zero or be written as nonstandard JSON. Validate every statistic consumed for an eligible player before conversion, aggregation or replacement of the saved snapshot. Preserve genuine numeric zeroes and existing statistical formulas.

## 2. Scope and non-goals

Validate consumed bootstrap statistics for eligible players and every completed history row; reject nonfinite output and serialize strict JSON. Do not change formulas, rounding, eligibility (`minutes > 0`), fixture defaults, history ordering/duplicate policy, publisher/browser/SQL validation, UI, credentials, workflows or dependencies. Fixture facts, duplicate history IDs and frontend/publisher validation remain separate repairs.

## 3. Assumptions and decisions

- Base: `99a7f480dccd5a936d60e0bf89b52cb079f051b7` (current main; only `players.json` advanced from the earlier `3c88f91` base).
- Source inspection of the saved official bootstrap (669 players, 451 eligible) found all consumed statistics present and non-null; numeric decimal statistics arrive as strings, counts as integers. `chance_of_playing_next_round` is legitimately null for many players and retains its existing 100 fallback.
- Four saved official element summaries (one per position, including zero-minute rows) likewise had all consumed history statistics present and non-null. Source evidence is recorded under `implementation/task-04/evidence/source/`.
- Required integer-like fields must be finite integer values (accept existing integer or numeric-string forms); required decimal fields must be finite numbers or numeric strings. Reject booleans, null, missing keys, empty/nonnumeric strings, NaN and infinities.
- Keep existing conversion/formula code unchanged after validation. A supplied numeric zero is valid. Optional chance remains nullable/missing with existing fallback.
- `write_json_atomically` must reject nonfinite numbers via `allow_nan=False` and preserve the previous file if serialization fails. Validate the completed candidate's finite numeric values before writing.

## 4. User/system journey

Validate bootstrap structure → validate consumed bootstrap statistics for eligible players → fetch histories → validate each completed history row's statistics → existing conversions/aggregations → validate finite output → strict atomic write. Any failure stops before replacing the saved file.

## 5. Data contract and invariants

Required bootstrap statistics: `now_cost`, `cost_change_event`, `cost_change_start`, `transfers_in_event`, `transfers_out_event`, `selected_by_percent`, `goals_scored`, `assists`, `clean_sheets`, `total_points`, `points_per_game`, `form`, `expected_goals`, `expected_assists`, `expected_goal_involvements`, `influence`, `creativity`, `threat`, `ict_index`, `bps`, `bonus`, `saves`, `defensive_contribution`; `minutes` already validated by bootstrap guard. Optional `chance_of_playing_next_round` may be null/missing but if present must be finite numeric.

Required history statistics per row: `minutes`, `total_points`, `goals_scored`, `assists`, `clean_sheets`, `expected_goals`, `expected_assists`, `expected_goal_involvements`, `influence`, `creativity`, `threat`, `ict_index`, `bps`, `bonus`, `saves`, `defensive_contribution`. Existing fixture/opponent/venue validation remains. Preserve zero-minute history rows and zero values.

## 6. Technical design

Add small pure validation helpers in `fpl_fetcher.py` (finite-number check, bootstrap-statistics check, history-statistics check, finite-output check) and call them at the existing boundaries. Do not alter `calc_stats`, `build_match_history_record` formulas or output field names. Use `json.dump(..., allow_nan=False)` in the atomic writer. No new module/package.

## 7. Acceptance criteria

- AC1: Missing/null/nonnumeric/nonfinite bootstrap statistics for eligible players fail before history requests or writes.
- AC2: Missing/null/nonnumeric/nonfinite history statistics fail before aggregation/writes; genuine zeroes and zero-minute rows remain valid.
- AC3: Optional null/missing chance retains 100 fallback; valid numeric strings remain accepted.
- AC4: Nonfinite candidate serialization fails and preserves previous file bytes; strict JSON output contains no NaN/Infinity.
- AC5: Valid source fixtures and saved official bootstrap/summaries pass; existing formulas/outputs remain unchanged for valid data; full suites pass.

## 8. Tests

Add failing regressions first for bootstrap/history missing and nonfinite fields, zero preservation, nullable chance, strict atomic write and last-good preservation. Update existing minimal fixtures to include all required fields without weakening their original assertions. Compare valid candidate outputs against base; validate saved official bootstrap and summaries read-only. Run full `npm test` with credentials removed.

## 9. Release/observability

Separate branch/draft PR; no merge/manual deployment/dispatch authorized. Merging later changes `fpl_fetcher.py` and will trigger the normal updater, so disclose that before owner approval. Preserve PR88 guard and owner-selected existing-key mode. Malformed upstream now fails visibly and keeps last-good data.

## 10. Completion record

| Check | Result |
|---|---|
| Regression before implementation | New 9-method suite: 295 failures / 56 errors across malformed subcases; old code accepted missing/nonfinite statistics and wrote NaN |
| Focused after implementation | 9 methods passed, including all malformed subcases, zero preservation, nullable chance, strict atomic write and last-good file preservation |
| All Python tests | 62 passed (53 existing + 9 new) |
| Full JavaScript tests | 164 passed / 27 suites, using the existing locked Jest installation |
| Official source compatibility | Saved official bootstrap (669 catalogue / 451 eligible) and four official summaries (one per position, including zero-minute rows) accepted without mutation |
| Valid-output parity | Complete candidate objects identical to base for ordinary live and zero-minute-history scenarios (excluding volatile `fetched_at`) |
| Formula preservation | AST of `calc_stats`, `build_match_history_record`, `build_player_identity`, `sort_match_history`, `validate_bootstrap_response`, `fetch_json`, `validate_completed_history`, `validate_fetch_completeness` unchanged; only `get_fpl_data` call sites and atomic writer changed |
| Scope | `fpl_fetcher.py`, new statistic regression file, existing fixture completions and this specification. No player data, UI, workflow, dependency, credential or SQL change |
| Release | Draft PR #91; GitHub CI [49517207257](https://github.com/omed7/PL-Players-Stats/actions/runs/49517207257) passed with Python 3.10; Vercel preview passed. No merge, manual deployment, dispatch or production write authorized |

No UI/browser smoke is required for this Python-only validation. The guard validates required source statistics and finite output; it does not change football formulas or claim full upstream completeness/freshness. Fixture defaults, duplicate history IDs and publisher/browser/SQL validation remain separate repairs.

## Decision log

| Date | Decision | Rationale |
|---|---|---|
| 2026-10-28 | Validate required statistics before existing conversions; keep formulas untouched | Prevent silent zero substitution/nonfinite output without changing football calculations |
