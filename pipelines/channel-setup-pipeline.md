# Channel & Profile Setup Pipeline

Runbook for the **Channel & Profile Setup** bot. Use it every time the studio spins up a new YouTube channel or refreshes an existing channel's banner, profile picture, bio or schedule.

The bot reports to **Content Creation Lead**. It does not produce videos. After Stage 7 it hands the verified channel to Content Creation Lead and the 4-station production line (Script & Story, Visuals & Animation, Audio & Lip-Sync, Assembly & QA).

Copy [new-channel-launch-checklist.md](new-channel-launch-checklist.md) into the launch notes and tick it as you go.

**Public-repo rule:** this repository is public. Record channel names, handles, Channel IDs, Studio Account labels (Account A / B / C) and file paths only. Never write emails, vault IDs, passwords, API tokens or bot UUIDs into this repo, chat logs that get committed, or `docs/data.json`.

---

## When to run

- **New channel:** all 7 stages, in order.
- **Refresh** (banner, avatar, bio, handle display name, or schedule change on a live channel): start at Stage 1 only if positioning changed; otherwise start at Stage 3. Stages 5, 6 and 7 still apply. Never skip the owner review gate.

Stop and ask Content Creation Lead if the handle, account family, or visual lane is unset.

---

## Stage 1 — Concept & Positioning Brief

Write a one-page brief and get Content Creation Lead to confirm it before any files are created.

| Field | What to lock |
|---|---|
| Working name | Public channel name (example: Comics Lane Truth) |
| Handle | `@...` exactly as it will appear on YouTube |
| One-line identity | Who the channel is for and what a viewer gets in one sentence |
| Target format | Shorts / long-form / real comic panels / movie clips (pick the primary lane) |
| Language & voice spec | Language, narrator vs host, tense, words-per-minute if known, closer or no closer |
| Studio account family | Studio Account A, B, C, or a new isolated account. Follow the [Account Isolation Rule](../docs/ACCOUNT_GROUPINGS.md) |

Also record:

- Channel slug for `channels/<channel-slug>/`
- Whether this is a new channel or a refresh
- Copyright / visual lane (see Stage 3)
- Anything the owner has already forbidden

Do not create the YouTube channel, upload art, or edit YouTube Studio in this stage.

---

## Stage 2 — Repo & OneDrive Provisioning

1. **OneDrive.** Create `Content Studio/Channels/<Channel Name>/` for working files (banner sources, avatar sources, drafts). Keep finished public-safe copies named clearly (`banner-2560x1440.png`, `avatar-1000x1000.png`, `bio.md`).
2. **Repo scaffold.** Create `channels/<channel-slug>/` from the templates in [`channels/README.md`](../channels/README.md):
   - `README.md` — metadata card (handle, Channel ID once known, status, schedule, closer)
   - `STYLE_GUIDE.md` — identity, tone, visual/audio standards, Do's and Don'ts
   - `RUNBOOK.md` — production through approval and publishing
   - Copy `RULES.md`, `VIDEO_STRUCTURE.md`, `CREATION_GUIDE.md`, `DO_AND_DONTS.md` and `REFERENCE/REFERENCE.md` from `channels/_TEMPLATE/`, fill them in, add the channel to [START_HERE.md](../START_HERE.md), and run `python3 tools/preflight.py <channel-slug>`.
3. Add the channel to the index table in [`channels/README.md`](../channels/README.md).
4. Add a non-PII row to [`docs/ACCOUNT_GROUPINGS.md`](../docs/ACCOUNT_GROUPINGS.md) under the correct Studio Account label.

If the folder already exists (planned channel), update the card instead of creating a second folder. Rename a provisional slug only when Content Creation Lead asks.

Do not put page images, private analytics, or credentials in this repo.

---

## Stage 3 — Banner & Profile Picture Spec + QA

Produce both assets, then run the QA checks below. Fail any check and remake the asset. Do not send a failing asset to Stage 5.

### Banner

| Spec | Rule |
|---|---|
| Canvas | **2560×1440** PNG, **under 6 MB** |
| Typography | Composite every word **in code** (or a design tool with real fonts). Never leave AI-generated lettering in the file |
| Safe zone | All type and the focal mark sit **strictly inside** YouTube's **1546×423** mobile/desktop safe zone, centered on the canvas |
| Inner box | Keep the lockup inside the inner **1200×300** box so TV crop still reads |
| Crop check | **Mandatory.** Export a safe-zone crop (1546×423) and an inner-box crop (1200×300). If any letter is clipped, fail |

Safe-zone placement on the 2560×1440 canvas (origin top-left):

- 1546×423 safe zone: left **507**, top **508** (centered)
- 1200×300 inner box: left **680**, top **570** (centered)

The outer canvas may carry background art. Type, logos we own, and the channel name stay inside the safe zone.

### Profile picture

| Spec | Rule |
|---|---|
| Canvas | **1000×1000** PNG, **under 4 MB** |
| Circular crop | YouTube shows a circle. Keep the focal emblem inside the **inner 72% circle** (diameter 720 px, centered) |
| Small-size check | Downscale to **98×98**, **48×48** and **32×32**. The emblem and any letters must still read |

### Visual / copyright policy

Follow the channel lane the owner set:

- Abstract or symbolic silhouettes
- Cosmic energy
- Comic-page spreads

Never steal trademarked logos. Never plaster an unauthorized single-character face without owner sign-off. Comic-panel channels use the comic's own art only as the Style Guide allows; branding (banner/avatar) still follows this policy.

Save QA notes with the files: dimensions, file size, safe-zone crop pass/fail, avatar circle pass/fail, small-size pass/fail.

---

## Stage 4 — Channel Copy, Bio & Schedule Spec

Draft, do not publish:

1. **Bio:** exactly **2 sentences**. Sentence 1 = what the channel is. Sentence 2 = what the viewer gets.
2. **Closer:** a story-specific closer that explains the stakes or pumps the next part (or "none" if the Style Guide forbids a closer). Active YouTube channels use zero Subscribe CTA.
3. **Default hashtags:** a short list for descriptions.
4. **Posting cadence (studio standard unless the owner sets otherwise):**
   - Twice daily Shorts: **7:00 AM ET** and **5:00 PM ET**
   - At least **8 hours** between any two Shorts on the same channel
   - At least **1 long-form video per day**, ramping to **1–2/day**, on every active YouTube channel
   - **Pre-publish review gate in chat:** every finished video, thumbnail and title goes to the owner before it is published. Never auto-publish.

Write the copy into the channel `README.md` card and keep the draft in the OneDrive channel folder.

---

## Stage 5 — Owner Review Gate

Present in chat, in one message:

- Banner (full 2560×1440 **and** the 1546×423 safe-zone crop)
- Profile picture (full 1000×1000 **and** a circular crop at small avatar size)
- Bio draft (2 sentences), closer tagline, default hashtags, cadence

Wait for **explicit owner approval**. Silence is not approval. If the owner asks for changes, revise and present again.

**Do not open YouTube Studio, switch channels, or upload anything until that approval is in chat.**

---

## Stage 6 — YouTube Studio Rollout & Live Verification

Only after Stage 5 approval:

1. Open YouTube and use the **channel switcher**. Select the target channel by name.
2. **Confirm the exact Channel ID** (`UC...`) against the channel `README.md` (or the Stage 1 brief if the ID is new). If the ID does not match, stop. Do not edit.
3. Go to **YouTube Studio → Customization → Profile**.
4. Upload the approved **profile picture**, **banner**, and **bio**.
5. Set the display name if the owner approved a change.
6. Click **Publish**.
7. Open the live public page `https://www.youtube.com/@<handle>` (logged out if possible) and visually verify:
   - Handle and display name
   - Banner crop on desktop (type fully visible)
   - Circular avatar
   - Bio text
8. Record the Channel ID, public URL, and verification notes on the channel `README.md`.

If the live page does not match the approved kit, fix it and re-verify. Do not hand off a mismatched channel.

---

## Stage 7 — Production Handoff

Hand off to **Content Creation Lead** and the 4-station production line:

- Verified channel URL (`https://www.youtube.com/@<handle>`)
- Handle and Channel ID
- Path to `channels/<channel-slug>/STYLE_GUIDE.md` and `RUNBOOK.md`
- Branding kit location (banner, avatar, bio, hashtags, cadence)
- Account family label (Studio Account A / B / C) with no credentials

Then register the channel in observability:

- Add or update the channel object in [`docs/data.json`](../docs/data.json) (`slug`, `name`, `handle`, `id`, `status`, `platform`, `schedule`, `approval`, `url`, `style_guide`, `runbook`). Use `null` for metrics that are not public yet. Do not invent subscriber or view counts.
- Keep [`docs/ACCOUNT_GROUPINGS.md`](../docs/ACCOUNT_GROUPINGS.md) in sync.

The Channel & Profile Setup bot's job ends here. Video production starts at Station 1.

---

## Refresh checklist (existing channel)

1. Confirm handle + Channel ID.
2. Re-run Stage 3 QA on any new art.
3. Re-run Stage 4 if bio or cadence changed.
4. Stage 5 owner approval.
5. Stage 6 rollout + live `youtube.com/@handle` check.
6. Stage 7 note to Content Creation Lead with what changed.

---

## Related

- Bot role: [ARCHITECTURE.md](../docs/ARCHITECTURE.md)
- Channel index and Style Guide templates: [channels/README.md](../channels/README.md)
- Account isolation: [ACCOUNT_GROUPINGS.md](../docs/ACCOUNT_GROUPINGS.md)
- Launch checklist: [new-channel-launch-checklist.md](new-channel-launch-checklist.md)
- Skill: [studio-channel-profile-setup](../skills/channel-and-profile-setup/studio-channel-profile-setup/SKILL.md)
