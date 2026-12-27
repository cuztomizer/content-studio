# YouTube Studio numbers: Gabriel's runbook

## What you do (summary)

1. In Google Cloud, make one project with three YouTube APIs, publish its consent screen to **In production**, and make a **Desktop app** OAuth client (about 10 minutes, steps 1 to 7 below).
2. On your Mac, give the downloaded client file to the helper once (step 8). It goes into the macOS Keychain, not chat and not this repo.
3. Run the sign-in helper and sign in **once per channel**: 19 sign-ins across 6 Google accounts (step 9).
4. Check that `status` says every channel is signed in, and that `fetch` saves a snapshot (step 10).
5. Say yes to the daily fetch (step 11), or tell Claude to turn it on.

Nothing here posts, uploads, or changes a channel. Both permissions are read-only.

## Where the numbers live, and why

YouTube Studio numbers stay on your Mac. A refresh token for each channel sits in the macOS Keychain. The numbers sit in a private folder, `~/.content-studio/studio-analytics/` (owner-only, never inside a git checkout). Claude sessions on the Mac read them from there. This public repo, its GitHub Actions logs, and the public dashboard never hold them.

Why (inferred): Google's YouTube API policy says an app "must not display or allow access to Authorized Data to anyone other than the authorizing user" (https://developers.google.com/youtube/terms/developer-policies, read Dec 27, 2026). The same policy has us delete a channel's data within 7 days of a revoke, which git history can't do. Keeping tokens on the Mac also keeps them away from this public repo's Actions, where any agent with push rights could read a repository secret.

**Needs your yes:** keeping the numbers in that private folder on your Mac, and running the fetch daily. Until you say yes, nothing is scheduled and nothing is fetched.

### Other options (not built as the default)

- **B. GitHub Actions to the console only.** The 30-minute refresh would fetch Studio numbers and send them only to your private console, never to `docs/data.json` or the logs. It works with the Mac off. But the refresh tokens would sit in this public repo's GitHub secrets, and the console's ingest would need new fields first.
- **C. Channel-level watch hours on the public dashboard** (the older design). `scripts/refresh_observability.py` can still do this, but only when the repo variable `YT_ANALYTICS_PUBLIC_WATCH_HOURS` is `true`. It is off. Turning it on publishes Authorized Data, which Google's policy above disallows (inferred), so it needs your explicit yes. If you choose it: set the variable, then pipe the secrets in without showing them: `python3 scripts/studio_analytics.py export-secret-json | gh secret set YT_ANALYTICS_REFRESH_TOKENS_JSON --repo cuztomizer/content-studio` (it exports only the dashboard's 7 channels), and set `YT_OAUTH_CLIENT_ID` and `YT_OAUTH_CLIENT_SECRET` the same way from the Keychain.
- **D. A private companion repo.** Rejected for now: git history keeps deleted numbers, as above.

## Your steps

### Google Cloud (once)

Use the Google account that should own the project. Any one of yours works. Sources: https://support.google.com/cloud/answer/15549257 and https://support.google.com/cloud/answer/15544987 (read Dec 27, 2026).

1. Go to https://console.cloud.google.com/projectcreate and create a project named `content-studio-analytics`.
2. Open **APIs & Services → Library**. Enable **YouTube Analytics API**, **YouTube Reporting API** and **YouTube Data API v3**.
3. Open **Google Auth Platform → Get started**. Set the app name to `Content Studio Analytics`, set the support email and the contact email to your own, choose **External**, and accept Google's policy.
4. Open **Branding**. Set the home page to `https://marketiz.ai`, the privacy policy to `https://marketiz.ai/privacy`, and the authorized domain to `marketiz.ai`. Save. (Any site you own works. Without these links, the **Publish app** button often stays grey (guess, from developer reports).)
5. Open **Data Access → Add or remove scopes**. Tick `.../auth/yt-analytics.readonly` and `.../auth/youtube.readonly`, click **Update**, then **Save**. That list is final: a Desktop client can't add scopes later without new sign-ins.
6. Open **Audience** and click **Publish app**, then confirm. The status must read **In production**. Don't submit for verification: under 100 users it isn't needed (https://support.google.com/cloud/answer/13464323).
7. Open **Clients → Create client**. Choose type **Desktop app**, name it `content-studio Mac`, and click **Create**. Click **Download JSON** right away, because Google shows the secret only now. Don't add a redirect URI; a Desktop client needs none.

### On your Mac

8. Store the client in the Keychain. Run this in the content-studio checkout:

   ```bash
   python3 scripts/studio_analytics.py import-client ~/Downloads/client_secret_*.json
   ```

   It prints nothing secret. Then move the downloaded file to the Trash.

9. Sign in each channel:

   ```bash
   python3 scripts/studio_analytics.py sign-in --missing
   ```

   For each channel it names, press Enter. In the browser: choose the Google account, then pick **that exact channel**. If Google says it "hasn't verified this app", click **Advanced**, then **Go to Content Studio Analytics**. Keep both permission boxes ticked and click **Continue**. The terminal says `Saved` and moves on; type `s` to skip a channel for later.

   - **How many sign-ins: 19, one per channel.** A refresh token reads only the channel picked on the consent screen, and each brand channel signs in as its own identity (https://developers.google.com/youtube/analytics/channel_reports, https://support.google.com/cloud/answer/15549945). The 7 dashboard channels are 5 on Studio Account A and 2 on Studio Account B. The other 12 are on 4 more Google accounts, listed in the private registry. One of those channels is signed in by its own account holder, not you.
   - If you pick the wrong channel, the helper says so and saves nothing. If it is another channel on the list, it offers to save it there instead.
   - To do one account at a time: `--account <letter>`. The letters are the private registry's own, not the Studio Account A and B labels. To redo one channel: `--slug nuvo-cuts`.

10. Check that it worked:

    ```bash
    python3 scripts/studio_analytics.py status
    python3 scripts/studio_analytics.py fetch
    python3 scripts/studio_analytics.py status
    ```

    `status` should list every channel as `signed in`. After `fetch`, `last fetch` should read `ok`. A `token_revoked_or_expired` means that channel needs `sign-in --slug <slug>` again. No numbers are printed; they are in `~/.content-studio/studio-analytics/latest.json`.

11. Turn on the daily fetch (this is the yes from "Where the numbers live"):

    ```bash
    python3 scripts/studio_analytics.py schedule
    ```

    It runs every day at 9:15 on this Mac. `unschedule` turns it off.

### Undo

- One channel: `python3 scripts/studio_analytics.py forget --slug <slug>`. It revokes the access at Google, deletes the token from the Keychain, and removes that channel's numbers from every snapshot.
- Everything: `unschedule`, then `forget` each channel, then delete the folder `~/.content-studio/studio-analytics`. In each Google account, https://myaccount.google.com/permissions shows **Content Studio Analytics**; remove it there. In Google Cloud you can delete the client or the whole project.

### The 7-day Testing trap

While the consent screen's status is **Testing**, Google ends every refresh token after 7 days (https://developers.google.com/identity/protocols/oauth2, read Dec 27, 2026). The daily fetch would then fail for every channel a week later with `token_revoked_or_expired`. So publish to **In production** (step 6) before the first sign-in. Tokens made while the app was still in Testing probably keep the 7-day limit (guess): sign those channels in again after publishing.

A token also stops working when it goes unused for 6 months, and Google deletes an OAuth client that has gone unused for 6 months. The daily fetch keeps both alive.

## What the fetch reads

For each signed-in channel, `fetch` makes 6 requests: a token refresh, a check that the token still reads that channel (1 YouTube Data API unit), and 4 YouTube Analytics reports:

- totals for the last 28 and 365 days: views, watch minutes, average view duration and percentage, and subscribers gained and lost
- 365 days split by content type (Shorts, on-demand video, live stream)
- the top 50 videos of the last 28 days, with the same metrics

Windows end 3 days back, because Analytics data runs 48 to 72 hours behind (https://developers.google.com/youtube/analytics/data_model). The long-form watch-hour figure is labelled an estimate: it counts on-demand and live minutes, and includes private and unlisted plays, which YouTube Partner Program hours leave out. A run stops at 200 requests, or at the first quota error, and records the rest as skipped. One channel's failure never stops the others.

`fetch --dry-run` runs the whole path against recorded fake Google answers (`tests/fixtures/yt_analytics/`) with no network and no writes.

## What Claude did and does next

Done (Dec 27, 2026):

- `scripts/studio_analytics.py`: the Keychain store, the sign-in (PKCE, account chooser, any loopback port, a check that both permissions were granted, and a check of which channel was picked), the all-channel fetch with per-channel isolation and a request budget, the dry run, `status`, `forget`, and the daily switch. Standard library only. `scripts/yt_analytics_oauth_setup.py` now runs the same sign-in.
- `scripts/refresh_observability.py` no longer reads Studio numbers unless `YT_ANALYTICS_PUBLIC_WATCH_HOURS` is `true`, and its long-form filter uses Google's documented value `VIDEO_ON_DEMAND` first.
- `scripts/check_privacy.py` now rejects per-video subscriber counts in `docs/data.json` and any private snapshot file, anywhere in this repo.
- Tests use fake tokens and recorded fake answers only.

Next, after your yes:

- Copy the private registry (all 19 channels with account letters) into the private folder, so `sign-in --missing` covers the 12 channels that aren't on the dashboard.
- Turn on the daily fetch if you'd rather Claude did it.
- Add impressions and click-through rate from the YouTube Reporting API. Its jobs only reach back 30 days from when they are created, so create them soon after the sign-ins. It needs no new sign-in.
- Feed the console from the same snapshot (private ingest), so the console needs no second round of 19 sign-ins (inferred).
