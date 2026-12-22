# New Channel Launch Checklist

Copy this file into the launch notes for each new channel or profile refresh. Tick every box. The Channel & Profile Setup bot owns the list until Stage 7 handoff.

Channel: _______________  
Handle: @_______________  
Channel ID: UC_______________  
Studio account family: Account ___  
Mode: new channel / refresh  
Date: _______________

Public-safe only: no emails, vault IDs, passwords, tokens or bot UUIDs on this checklist.

## Stage 1 — Concept & Positioning Brief
- [ ] Working name locked
- [ ] Handle (`@...`) locked
- [ ] One-line identity written
- [ ] Target format chosen (Shorts / long-form / real comic panels / movie clips)
- [ ] Language and voice spec written
- [ ] Studio account family chosen (Account Isolation Rule checked)
- [ ] Content Creation Lead confirmed the brief

## Stage 2 — Repo & OneDrive Provisioning
- [ ] OneDrive folder created: `Content Studio/Channels/<Channel Name>/`
- [ ] Repo folder scaffolded: `channels/<channel-slug>/` (`README.md`, `STYLE_GUIDE.md`, `RUNBOOK.md`)
- [ ] Channel added to [`channels/README.md`](../channels/README.md)
- [ ] Non-PII row added to [`docs/ACCOUNT_GROUPINGS.md`](../docs/ACCOUNT_GROUPINGS.md)

## Stage 3 — Banner & Profile Picture Spec + QA
- [ ] Banner is 2560×1440 PNG and under 6 MB
- [ ] Banner typography composited in code (no garbled AI text)
- [ ] All banner type sits inside the 1546×423 safe zone
- [ ] Banner lockup sits inside the inner 1200×300 box
- [ ] Mandatory safe-zone crop check passed
- [ ] Profile picture is 1000×1000 PNG and under 4 MB
- [ ] Focal emblem sits inside the inner 72% circle
- [ ] Avatar still reads at 98×98, 48×48 and 32×32
- [ ] Visual lane followed (abstract/symbolic silhouettes, cosmic energy, or comic-page spreads per owner direction)
- [ ] No stolen trademarked logos
- [ ] No unauthorized single-character faces without owner sign-off

## Stage 4 — Channel Copy, Bio & Schedule Spec
- [ ] 2-sentence channel bio drafted
- [ ] Story-specific closer drafted (or "none"); active YouTube channels use zero Subscribe CTA
- [ ] Default hashtags listed
- [ ] Cadence set (standard: twice daily Shorts 7:00 AM ET / 5:00 PM ET with ≥8-hour spacing between Shorts, plus at least 1 long-form video per day)
- [ ] Pre-publish review gate in chat written into the channel card

## Stage 5 — Owner Review Gate
- [ ] Banner, safe-zone crop, profile picture, circular avatar crop, and bio draft posted in chat
- [ ] Explicit owner approval received
- [ ] YouTube Studio still untouched

## Stage 6 — YouTube Studio Rollout & Live Verification
- [ ] Switched to the channel with the YouTube channel switcher
- [ ] Exact Channel ID confirmed before any edit
- [ ] Avatar, banner and bio uploaded in YouTube Studio → Customization → Profile
- [ ] Published
- [ ] Live public page `youtube.com/@handle` visually verified (name, banner crop, avatar, bio)
- [ ] Channel ID and URL written on the channel `README.md`

## Stage 7 — Production Handoff
- [ ] Verified URL, handle, Style Guide and branding kit handed to Content Creation Lead
- [ ] 4-station production line notified (Script & Story, Visuals & Animation, Audio & Lip-Sync, Assembly & QA)
- [ ] Channel registered in [`docs/data.json`](../docs/data.json) (metrics `null` if not public yet)
- [ ] Account groupings still accurate

Handoff complete: _______________
