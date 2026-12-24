# YouTube Analytics watch hours and subscriber acquisitions

The observability refresh can fill rolling 365-day **long-form** watch hours and per-video **subscribers gained / lost** from the YouTube Analytics API. The GitHub Actions job does this with no daily AI token cost. Public scrapes still run when Analytics secrets are missing.

Gabriel approved publishing those **channel-level** watch-hour totals in public `docs/data.json` and on the observability dashboard. Per-video subscriber acquisitions (`subscribersGained`, `subscribersLost`, and net subs) may also be published so each channel page can compare launches. Per-video watch time, revenue, and earnings stay out of this repo. The subscriber report may request `estimatedMinutesWatched` in the same Analytics query; those per-video minutes are discarded and never written.

Shorts never count toward watch hours. The refresh queries `estimatedMinutesWatched` with a long-form content-type filter and converts minutes to hours. When OAuth is not configured, per-video subscriber cells stay empty and the dashboard shows **OAuth pending** instead of zeros.

## One-time Google Cloud setup

1. Create or open a Google Cloud project.
2. Enable **YouTube Analytics API** and **YouTube Data API v3**.
3. Configure the OAuth consent screen. Add the studio Google accounts that own the brand channels as test users if the app is still in Testing.
4. Create an OAuth client of type **Desktop app**.
5. Add this authorized redirect URI: `http://127.0.0.1:8765`

Keep the client ID and client secret out of git.

## Authorize each brand channel once

On a machine with a browser:

```bash
export YT_OAUTH_CLIENT_ID='<desktop client id>'
export YT_OAUTH_CLIENT_SECRET='<desktop client secret>'
python3 scripts/yt_analytics_oauth_setup.py --slug multiverse-what-ifs
```

Sign in and pick the **brand channel**, not a personal channel. The helper prints JSON like:

```json
{
  "multiverse-what-ifs": "<refresh token>"
}
```

Repeat for every YouTube channel slug. Merge the objects into one JSON map.

## GitHub Actions secrets

In the `content-studio` repository, add:

| Secret | Value |
|---|---|
| `YT_OAUTH_CLIENT_ID` | Desktop OAuth client ID |
| `YT_OAUTH_CLIENT_SECRET` | Desktop OAuth client secret |
| `YT_ANALYTICS_REFRESH_TOKENS_JSON` | JSON object of channel slug → refresh token |

The scheduled **Refresh observability dashboard** workflow already passes those secrets into `scripts/refresh_observability.py`. If a secret is missing, a channel has no token, or Google returns `invalid_grant`, that channel falls back to the public-page behavior: `0h` with no long-form uploads, otherwise `N/A — public API`. Per-video subscriber gained / lost stay `null` and the channel page shows **OAuth pending**.

## Local refresh

```bash
export YT_OAUTH_CLIENT_ID='<desktop client id>'
export YT_OAUTH_CLIENT_SECRET='<desktop client secret>'
export YT_ANALYTICS_REFRESH_TOKENS_JSON='{"multiverse-what-ifs":"<refresh token>"}'
python3 scripts/refresh_observability.py
```

Do not paste tokens into issues, pull requests, chat logs, or tracked files.
