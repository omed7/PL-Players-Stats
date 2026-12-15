# Feature Specification — Complete data validation and sorting edge cases

**Status:** Implemented; local tests and current-snapshot compatibility verified; PR/CI pending

**Owner:** omed7

**Date:** 2026-12-15

**Related PR:** Branch `fix/complete-data-validation`, targeting main after PR93.

## 1. Outcome

Corrupt player records must not pass publisher/browser checks, database required-field checks must not fail open on missing JSON keys, and degraded history/FDR ordering must not mislead. Preserve valid data and formulas.

## 2. Scope

- Publisher: validate player records, finite numbers, timezone-aware fetch timestamp; strict hash JSON.
- Browser schema classifier: reject malformed schema-v2 player records (non-object, invalid element_id, nonfinite numbers).
- SQL: add null-safe publication validation migration.
- History ordering: one total order for mixed missing/present kickoff times (missing first, then valid time, then fixture ID).
- FDR: unknown average difficulty is `null` and sorts after known averages.

## 3. Verification

- Publisher tests: 16 passed; current 467-player snapshot accepted.
- Browser classifier accepts current 467-player snapshot.
- Focused JS tests: 38 passed across schema/history/FDR/loader.
- Full suites: 77 Python + 169 JS / 27 suites passed.
- SQL migration added but not applied to live database; owner must apply separately.
- No player data, formulas, credentials, workflow or dependencies changed.

## 4. Release

Separate draft PR; no merge/manual deployment/dispatch authorized. Merging changes `fpl_fetcher.py`? No, this PR does not change fetcher; it changes publisher/browser/SQL/helpers. Merging does not trigger the data updater unless `fpl_fetcher.py` changes. SQL migration requires separate application.

## 5. Limits

SQL migration is structurally reviewed, not executed against live Supabase. Existing UI/cache/account/maintenance repairs remain separate.
