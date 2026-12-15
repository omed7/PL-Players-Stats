# Feature Specification — UI, account isolation, recovery and maintenance

**Status:** Implemented; local tests verified; PR/CI pending

**Owner:** omed7

**Date:** 2026-12-15

**Related PR:** Branch `fix/ui-account-interactions`, targeting main after PR94.

## 1. Outcome

Finish remaining audit repairs: phone layout/accessibility, account cache isolation and stale request guards, request deadlines/service-worker cache safety, and basic maintenance.

## 2. Changes

- CSS: mobile Team panel full-row flex basis; account button auto width/no wrap; higher secondary-text contrast; player-detail button reset/focus.
- HTML: labels/aria labels for minutes, percentage toggle, price sliders and search; pinned Supabase SDK `2.117.3`.
- JS: player names are keyboard-accessible buttons; watchlist-only results refresh after unstar; history metric/focus preserved; account-scoped local cache prevents A→B import; stale account/team request guards; dialog invoker preserved.
- Loaders: bounded request deadlines for public snapshot and team lookup; stalled primary falls back to static.
- Service worker: clone response synchronously, catch cache failures, exact Team ID query fallback for `/api/fpl-team`.
- README expanded; Supabase browser SDK pinned.

## 3. Verification

- JavaScript: 172 tests / 27 suites passed.
- Python: 77 tests passed.
- No player data, formulas, credentials, workflow or database changes.

## 4. Release

Separate draft PR; no merge/manual deployment/dispatch authorized. Merging does not change `fpl_fetcher.py`, so it does not trigger the data updater. Existing repository key and deferred environment-only isolation unchanged.

## 5. Limits

Browser layout/accessibility changes are covered by source/CSS checks and existing tests, not a fresh live-device audit in this pass. SQL migration from PR94 still requires separate application.
