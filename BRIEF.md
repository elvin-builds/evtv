# evtv: current task

**Status:** in progress
**Date:** 2026-12-31

Automatic link check and repair.

## Goal

The playlist repairs itself. A channel that does not open in Azerbaijan, or that freezes, gets a working link without anyone doing it by hand.

## What the first test showed (2026-12-31, branch `test/stream-check`)

- `tools/stream_test.py` follows a stream like a player and counts freezes. It caught the problem: 2 to 3 freezes in 10 minutes for NOW TV and the old Show TV link, 0 for the new Show TV link.
- Globalping (public test points, HTTP API) has working points in Azerbaijan. The new Show TV link opened from all of them, 24 of 24 playlists and 12 of 12 video segments.
- `turknet.ercdn.net` often does not answer playlist requests within 15 seconds, from Azerbaijan and from the GitHub server. In the playlist it is used by NOW TV, A Haber and Minika Çocuk.
- Video segments of `turknet.ercdn.net` answered 404 to the Azerbaijan points. Cause to be checked, possibly links tied to one visitor. So a 404 there must not count as "dead" yet.
- `izone.az` did not open from the GitHub server. From Azerbaijan it answered 404 on some networks and nothing on others, only Show TV was tried. TRT Belgesel from the same server does play on the TV. So its links need a rule of their own.
- Limits: 250 tests an hour without an account, 500 with a free account. From 2027-02-22 a test of a full link needs an account.

## Rules

- Runs in GitHub Actions every 6 hours. No Claude needed.
- A bad channel is checked again within the same run: 3 checks in about one hour. It is replaced only if it stays bad, and only by a link that passed the same test. (Decided 2026-12-31: waiting for the next runs would take 12 to 18 hours.)
- A channel that never opened from the test points is marked "cannot be checked" and is not touched.
- New links come from `BACKUP-LINKS.md` and open public lists, matched by exact channel name or guide id.
- Never used: links with logins or personal or expiring tokens, paid channels, ways around a block.
- Only one entry per channel changes. In "Əsas kanallar" the same link is used with `#fav` at the end.
- If the check itself fails, or more than 10 channels look bad at once, nothing changes and an Issue is opened.
- The Globalping token is stored only in GitHub Secrets as `GLOBALPING_TOKEN`.

## Steps

| # | Step | Status (todo, in progress, done) | Result |
|---|---|---|---|
| 1 | Move the channel list into the repo as one data file and generate `evtv.m3u` from it. The result must be identical to the current playlist | todo | |
| 2 | Extend `tools/stream_test.py` to all channels: opens, freezes, speed from Azerbaijan. Stay under the hourly limit: 1 test point first, 3 to confirm a problem | todo | |
| 3 | Solve the 404 and the `izone.az` cases above, so that a playing channel is never marked bad | todo | |
| 4 | Run the check for all channels without changing anything. Compare with what plays on the TV | todo | |
| 5 | Search for a new link, test it, replace it, write it to CHANGELOG, commit | todo | |
| 6 | Open one Issue per channel when no working link is found, close it when the channel works again | todo | |
| 7 | Schedule every 6 hours. GitHub stops schedules after 60 days without repo activity, so write a small status file once a month | todo | |
| 8 | Test on a copy of the playlist: put in a dead link and a freezing link, and check that both are replaced | todo | |
| 9 | Film channels: find free, openly broadcast ones, run the same test, propose the list. Added only after approval | todo | |
| 10 | Weekly Claude scheduled task: for channels in open Issues or in the open items below, search the web for a new link and add it to `BACKUP-LINKS.md`, section "Candidates". It never changes `evtv.m3u`. The normal check must test these candidates | in progress | Created 2026-12-31 as "evtv: weekly link search", every Saturday 10:39 Baku time. First run 2027-01-02, result to be checked |
| 11 | Documentation updated: README, docs/RUNBOOK.md, CHANGELOG | todo | |

## Do not touch

- The address of `evtv.m3u` (the TV app reads it), the channel names, their order and the group names.
- Channels that play today, until step 8 has passed.

## Checks

- After every change: unique links, all channels present, file identical on GitHub.
- Step 8 passed before the schedule may change the real playlist.

## Open items

- NOW TV has no better link yet.
- Freezing caused by the TV box or its Wi-Fi cannot be seen by this system.
- The common project files (STATUS, DECISIONS, KNOWLEDGE, AGENTS, hooks) are not installed here. This repo is public, so this waits for a decision.
