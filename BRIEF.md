# BRIEF: automatic link check and repair

Status: ready
Approved: 2026-12-31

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
- A link is replaced only after 3 bad checks in a row, and only by a link that passed the same test.
- A channel that never opened from the test points is marked "cannot be checked" and is not touched.
- New links come from `BACKUP-LINKS.md` and open public lists, matched by exact channel name or guide id.
- Never used: links with logins or personal or expiring tokens, paid channels, ways around a block.
- Only one entry per channel changes. In "Əsas kanallar" the same link is used with `#fav` at the end.
- If the check itself fails, or more than 10 channels look bad at once, nothing changes and an Issue is opened.
- The Globalping token is stored only in GitHub Secrets as `GLOBALPING_TOKEN`.

## Steps

| # | Step | Status |
|---|---|---|
| 1 | Move the channel list into the repo as one data file and generate `evtv.m3u` from it. The result must be identical to the current playlist | not started |
| 2 | Extend `tools/stream_test.py` to all channels: opens, freezes, speed from Azerbaijan. Stay under the hourly limit: 1 test point first, 3 to confirm a problem | not started |
| 3 | Solve the 404 and the `izone.az` cases above, so that a playing channel is never marked bad | not started |
| 4 | Run the check for all channels without changing anything. Compare with what plays on the TV | not started |
| 5 | Search for a new link, test it, replace it, write it to CHANGELOG, commit | not started |
| 6 | Open one Issue per channel when no working link is found, close it when the channel works again | not started |
| 7 | Schedule every 6 hours. GitHub stops schedules after 60 days without repo activity, so write a small status file once a month | not started |
| 8 | Test on a copy of the playlist: put in a dead link and a freezing link, and check that both are replaced | not started |
| 9 | Film channels: find free, openly broadcast ones, run the same test, propose the list. Added only after approval | not started |
| 10 | Weekly Claude scheduled task on one account: only when an Issue is open, search the web for a new link and add it to the backup links. The normal check then tests it | not started |
| 11 | Documentation updated: README, docs/RUNBOOK.md, CHANGELOG | not started |

## Open items

- NOW TV has no better link yet.
- Freezing caused by the TV box or its Wi-Fi cannot be seen by this system.
- The common project files (STATUS, DECISIONS, KNOWLEDGE, AGENTS, hooks) are not installed here. This repo is public, so this waits for a decision.
