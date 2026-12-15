# Feature Specification — Reject duplicate match-history fixture IDs

**Status:** Implemented; local tests and source compatibility verified; PR/CI pending

**Owner:** omed7

**Date:** 2026-12-15

**Related PR:** Branch `fix/validate-history-duplicates`, targeting main after PR92.

## 1. Outcome

A duplicated completed-match row must not be counted twice in minutes, points or other aggregates. Validate that each player's history has unique positive fixture IDs before sorting/aggregation. A legitimate double gameweek with two different fixture IDs remains valid.

## 2. Scope and non-goals

Validate history fixture IDs for uniqueness and positive integer identity before aggregation. Do not change formulas, history ordering, statistics validation, fixture facts, publisher/browser/SQL checks, UI, credentials, workflows or dependencies.

## 3. Assumptions and decisions

- Base: `7cd19d6cfd0bbd0f7889cdef5b84bac6d9e985eb` (current main after PR92 and its automatic data refresh).
- Each completed history row must have a positive integer `fixture` ID (booleans are not IDs). Duplicate IDs within one player's history are a source error; fail visibly rather than silently deduplicating or double-counting.
- Different fixture IDs in the same round are valid and represent a double gameweek.
- Empty history remains valid where existing preseason rules allow it.

## 4. User/system journey

Fetch player history → validate completed history/statistics → validate unique fixture IDs → sort/build match records/aggregate → write. Duplicate/invalid fixture IDs fail before output write, preserving last-good data.

## 5. Data contract and invariants

For each nonempty completed history, every row must be an object with positive integer `fixture`; all fixture IDs within that player's history must be unique. Existing fixture/opponent/venue and statistics validation remain. Preserve zero-minute rows and valid DGW rows with distinct IDs.

## 6. Technical design

Add a small pure `validate_history_fixture_ids(history, player_name)` helper in `fpl_fetcher.py` and call it after history statistics validation, before sorting/aggregation. No new module/package.

## 7. Acceptance criteria

- AC1: Duplicate fixture ID within one player's history fails before write.
- AC2: Two different fixture IDs in the same round (DGW) remain valid.
- AC3: Missing/nonpositive/noninteger fixture IDs fail with a contextual error.
- AC4: Valid histories and existing suites pass; no formula/output change for valid data.
- AC5: Saved official summaries accepted; no production write during development.

## 8. Tests

Add failing regressions first for duplicate IDs, valid DGW, invalid IDs and last-good preservation. Run full `npm test` with credentials removed.

## 9. Release/observability

Separate branch/draft PR; no merge/manual deployment/dispatch authorized. Merging later changes `fpl_fetcher.py` and will trigger the normal updater; disclose before owner approval. Preserve PR88 guard and existing-key mode.

## 10. Completion record

| Check | Result |
|---|---|
| Regression before implementation | New 4-method suite: 3 failures (duplicate IDs accepted, invalid IDs accepted) |
| Focused after implementation | 4 methods passed, including duplicate rejection, valid DGW, invalid IDs and last-good file preservation |
| All Python tests | 73 passed (69 existing + 4 new) |
| JavaScript tests | 164 passed / 27 suites |
| Official source compatibility | Four saved official summaries: 60 history rows accepted; current snapshot has zero players with duplicate history IDs |
| Formula preservation | AST of all existing functions except `get_fpl_data` unchanged |
| Scope | `fpl_fetcher.py`, new duplicate-history regression file and specification. No player data, UI, workflow, dependency, credential or SQL change |
| Release | Draft PR #93; GitHub CI [49576964587](https://github.com/omed7/PL-Players-Stats/actions/runs/49576964587) passed; Vercel preview passed. No merge, manual deployment, dispatch or production write authorized |

No UI/browser smoke is required for this Python-only validation. Duplicate fixture IDs now fail before aggregation; legitimate DGWs with different fixture IDs remain valid. Publisher/browser/SQL validation and UI/cache/account repairs remain separate.

## Decision log

| Date | Decision | Rationale |
|---|---|---|
| 2026-12-15 | Require unique positive fixture IDs per player history | Prevent double-counted matches while preserving legitimate DGWs |
