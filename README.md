# PL-Players-Stats — FPL Omed

Personal Fantasy Premier League player-statistics dashboard for Omed.

## What it does
- Player table with Last 5 / Last 10 / Season statistics, sorting, filters and fixtures.
- Official FDR heatmap, watchlist, player comparison and player-detail history.
- Optional public FPL Team ID lookup for squad filtering.
- Google sign-in with Supabase-backed watchlist/team preferences; local storage fallback.
- Daily GitHub Actions updater fetches public FPL data, validates it, publishes to Supabase and saves `players.json`.

## Local development
Requirements: Python 3.10+, Node 22+.

```bash
npm ci
npm test
python3 -m http.server 8000
```

Open `http://localhost:8000/`.

## Data flow
1. `fpl_fetcher.py` validates the public FPL bootstrap, player histories and statistics, then atomically writes `players.json`.
2. `supabase_publisher.py` validates the snapshot and publishes it through the server-only Supabase RPC.
3. The browser reads the current Supabase snapshot first and falls back to static `players.json`.
4. `api/fpl-team.js` provides the same-origin public Team ID lookup.

## Tests
- JavaScript: `npm run test:js` (Jest).
- Python: `npm run test:python` (unittest).
- Full suite: `npm test`.

## Deployment and operations
- Production: https://fpl-omed.vercel.app/
- Data updater: `.github/workflows/update_data.yml` (main-only, protected `fpl-data-production` environment).
- Operations runbook: `docs/runbooks/public-data-publication-operations.md`.
- Engineering guide: `docs/agent-workflow/FPL-Engineering-Guide.md`.

## Notes
- The site is for personal use; the repository is public by choice.
- Never commit service-role keys or FPL credentials.
- The browser Supabase SDK is pinned to an exact version in `index.html`.
