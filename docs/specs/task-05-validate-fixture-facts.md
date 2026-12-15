# Feature Specification — Validate fixture facts instead of inventing defaults

**Status:** Implemented; local tests and source compatibility verified; PR/CI pending

**Owner:** omed7

**Date:** 2026-12-15

**Related PR:** Branch `fix/validate-fixture-facts`, targeting main after PR91.

## 1. Outcome

If FPL omits a fixture's venue or difficulty, the updater must not invent “home” or “difficulty 3.” Validate the fixture collection and each upcoming fixture's identity, venue and difficulty before building output. Preserve valid fixtures and existing output fields.

## 2. Scope and non-goals

Validate `fixtures` collection presence/type and upcoming fixture facts (`id`, `event`, `is_home`, `difficulty`, `team_h`, `team_a`) before conversion. Do not change fixture difficulty formulas, BGW rules, history ordering/duplicate policy, statistics validation, publisher/browser/SQL checks, UI, credentials, workflows or dependencies.

## 3. Assumptions and decisions

- Base: `736641033e4db8338915817b906caf5e1c01dd1f` (current main after PR91 and its automatic data refresh).
- Saved official element summaries show all fixture fields present: `is_home` boolean, `difficulty` integer, positive team IDs, fixture ID and event.
- Missing or wrong-type `fixtures` collection is a source error; an empty list remains valid.
- Upcoming fixtures require explicit boolean `is_home`, integer `difficulty` (1–5), positive integer `id`, `event`, `team_h`, `team_a`, and distinct home/away teams. Do not infer venue from team order or default difficulty to 3.
- Keep existing output field names and values for valid fixtures. Finished fixtures are filtered as before; only upcoming fixtures are converted.

## 4. User/system journey

Fetch player history → validate `fixtures` is a list of objects → filter upcoming fixtures → validate each upcoming fixture's facts → build existing fixture record. Any missing/invalid fact fails the player processing before output write, preserving last-good data.

## 5. Data contract and invariants

`fixtures` must be present and a list. Each upcoming fixture must have positive integer `id` and `event`, boolean `is_home`, integer `difficulty` in 1–5, positive integer `team_h`/`team_a` with `team_h != team_a`. Opponent is `team_a` when home, `team_h` when away. Existing `fixture_id`, `gw`, `opponent_id`, `opponent`, `opponent_logo`, `difficulty`, `is_home` output fields remain unchanged for valid data. Never infer BGW from absent fixtures.

## 6. Technical design

Add small pure fixture validation in `fpl_fetcher.py`; update `build_fixture_record` to require explicit facts; validate the `fixtures` collection in `get_fpl_data` before filtering. No new module/package.

## 7. Acceptance criteria

- AC1: Missing/wrong-type `fixtures` collection fails before write.
- AC2: Upcoming fixture missing `is_home` or `difficulty` fails instead of defaulting to home/3.
- AC3: Invalid fixture ID/event/team IDs or difficulty type/range fails.
- AC4: Valid home/away fixtures produce the same output as before; empty fixtures list remains valid.
- AC5: Existing tests and full suites pass; official saved summaries accepted; no production write during development.

## 8. Tests

Add failing regressions first for missing collection, missing venue/difficulty, invalid types/IDs and valid home/away output. Update existing fixtures only if needed without weakening assertions. Run full `npm test` with credentials removed.

## 9. Release/observability

Separate branch/draft PR; no merge/manual deployment/dispatch authorized. Merging later changes `fpl_fetcher.py` and will trigger the normal updater; disclose before owner approval. Preserve PR88 guard and existing-key mode.

## 10. Completion record

| Check | Result |
|---|---|
| Regression before implementation | New 7-method suite: 31 failures across missing/wrong fixture facts |
| Focused after implementation | 7 methods passed, including missing collection, missing venue/difficulty, invalid IDs/types and valid home/away output |
| All Python tests | 69 passed (62 existing + 7 new) |
| JavaScript tests | 164 passed / 27 suites |
| Official source compatibility | Four saved official summaries: 92 upcoming fixtures accepted; valid fixture outputs equal to base |
| Formula preservation | AST of all existing functions except `build_fixture_record` and `get_fpl_data` unchanged |
| Scope | `fpl_fetcher.py`, new fixture regression file and specification. No player data, UI, workflow, dependency, credential or SQL change |
| Release | Draft PR #92; GitHub CI [49520637714](https://github.com/omed7/PL-Players-Stats/actions/runs/49520637714) passed; Vercel preview passed. No merge, manual deployment, dispatch or production write authorized |

No UI/browser smoke is required for this Python-only validation. Valid fixtures keep the same output; missing facts now fail instead of inventing home/difficulty 3. BGW rules, history duplicates and publisher/browser/SQL validation remain separate repairs.

## Decision log

| Date | Decision | Rationale |
|---|---|---|
| 2026-12-15 | Require explicit fixture venue/difficulty instead of defaults | Prevent invented football facts while preserving valid output |
