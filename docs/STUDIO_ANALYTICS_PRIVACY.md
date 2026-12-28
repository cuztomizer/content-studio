# Content Studio Analytics: privacy policy

Last updated: December 27, 2026

Content Studio Analytics is a small private tool, `scripts/studio_analytics.py` in this repository. Gabriel Jimenez runs it on Gabriel's own Mac to read YouTube Analytics for the YouTube channels whose owners sign in to it. It isn't offered to anyone else.

This is the text for the privacy link on the tool's Google consent screen (see `docs/YT_ANALYTICS_SETUP.md`, step 4). Google requires that link to describe how the app handles Google user data (https://support.google.com/cloud/answer/15549049, read Dec 27, 2026). The YouTube developer policies list what it must say (https://developers.google.com/youtube/terms/developer-policies, section III.A, read Dec 27, 2026).

## YouTube API Services

This tool uses YouTube API Services. By using it, you agree to be bound by the YouTube Terms of Service: https://www.youtube.com/t/terms. The Google Privacy Policy covers what Google does with your data: https://policies.google.com/privacy.

## What it reads

It reads one channel per consent. That is the channel you pick on Google's consent screen. Both permissions are read-only:

- **The channel's id and title** (YouTube Data API, `youtube.readonly`). The tool uses them to check that it reads the channel you picked.
- **That channel's YouTube Analytics reports** (`yt-analytics.readonly`): views, watch time, average view duration and percentage, and subscribers gained and lost. It reads them for the whole channel, by content type, and for its top videos.

It can't upload, edit, delete or post anything. It reads nothing else from your Google account.

## Where it keeps it, and who sees it

Everything stays on Gabriel's Mac:

- Each channel's access token sits in the macOS Keychain.
- The numbers sit in an owner-only folder outside every code repository.

Nothing is sent to a server, published, sold, or shared with anyone or any service, and nothing is used for advertising. No third party serves content or ads through this tool. It uses no cookies. On the Mac it stores only the tokens and numbers described here.

## How long it keeps it

The numbers are kept as dated daily snapshots while access lasts.

- If access to a channel stops working, for example because you removed it, the next daily run notices. A week later, the tool deletes that channel's numbers and its token.
- `forget` deletes a channel's token and numbers at once, and revokes the access at Google.

## How to revoke access

You can revoke access any time in either of these ways:

- On Google's security settings page, https://security.google.com/settings/security/permissions, remove **Content Studio Analytics**.
- Ask Gabriel to run `forget` for your channel.

## Questions or complaints

Ask Gabriel directly, or open an issue at https://github.com/cuztomizer/content-studio/issues. Issues there are public, so don't post account details in them.
