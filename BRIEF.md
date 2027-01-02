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
| 1 | Move the channel list into the repo as one data file and generate `evtv.m3u` from it. The result must be identical to the current playlist | done | `channels.json`, `tools/playlist.py`. The built file is identical |
| 2 | Extend `tools/stream_test.py` to all channels: opens, freezes, speed from Azerbaijan. Stay under the hourly limit: 1 test point first, 3 to confirm a problem | done | `tools/check.py`. Opening and freezes of all 54 channels. Speed is not measured separately: the test points read only 10 KB, a slow server shows up as freezes |
| 3 | Solve the 404 and the `izone.az` cases above, so that a playing channel is never marked bad | done | 404: the test points cut long playlists after 10 KB, so the last link was incomplete. izone.az: opens only from a part of the networks in Azerbaijan, so 6 points are asked before it counts as closed |
| 4 | Run the check for all channels without changing anything. Compare with what plays on the TV | done | Done 2026-12-31: every channel can be checked. Bad: NOW TV, Kanal S, APA TV, Kəpəz TV. Comparison with the TV: to be done for the last three |
| 5 | Search for a new link, test it, replace it, write it to CHANGELOG, commit | done | Tested without writing, first real run started |
| 6 | Open one Issue per channel when no working link is found, close it when the channel works again | in progress | First real run started |
| 7 | Schedule every 6 hours. GitHub stops schedules after 60 days without repo activity, so write a small status file once a month | done | Every 6 hours: 05:23, 11:23, 17:23, 23:23 in Baku (until 2027-01-01: 04:17 and so on). `status.json` changes at least once a month |
| 8 | Test on a copy of the playlist: put in a dead link and a freezing link, and check that both are replaced | done | Dead link of AzTV: found and replaced. Freezing: found 3 of 3 times on NOW TV, no better link exists. Old link of Show TV did not freeze in its first 5 minutes, so rare freezes are found only in some runs |
| 9 | Film channels: find free, openly broadcast ones, run the same test, propose the list. Added only after approval | done | Approved and added 2027-01-01 without a separate group: TV8, TV4, A2, 360, Kanal 7, CNBC-e, Смотрим 100% Сериал. TV8 and Kanal 7 to be checked on the TV. Not usable: TRT 2, FX, teve2, Cine 1, Kino 24, Antenna channels |
| 10 | Daily Claude scheduled task: looks that the check runs every 6 hours, repairs it when it fails, searches the web for links for channels in open Issues, tells the owner which links changed | done | "evtv: daily health check and link search", every day 10:39 in Baku. New Issues are searched for 3 days, older ones on Saturdays. It never changes channels or groups. First run 2027-01-01, 10:39 to 10:49, worked to the end: moved the schedule, added 2 candidate links, pushed to main |
| 12 | Hide channels that do not work, keep searching, bring them back automatically (approved 2027-01-01) | done | First real run 2027-01-01 11:30 to 12:51: MTV Azərbaycan and Biznes TV stayed hidden, no working channel was hidden. To be seen: a channel that comes back |
| 13 | Check freezing from Azerbaijan too, so that local channels are not called bad by mistake (approved 2027-01-01) | done | First real run: Kanal S, APA TV and Kəpəz TV freeze at GitHub, move on 97 to 100% in Azerbaijan, no longer called bad |
| 14 | Start the check without GitHub's schedule: timer of 6 hours (asked for 2027-01-01) | done | The timer started a check by itself on 2027-01-01 at 18:58, 6 hours after it was set. GitHub's own schedule also started its first run that day, at 19:52, about 2.5 hours late |
| 15 | Own build of Channelbox (approved 2027-01-01, "bug istəmirəm"): cap the reload time of live playlists, start video without IDR frames, find sound that the playlist does not name. All existing tests and new tests for each change must pass before an APK is made | in progress | code and tests done, release v1.0.1 (ready settings, tested on Android TV 11 like the stick) published 2027-01-02; waits for the install and 10 minutes of Xəzər TV on the TV (owner), then MTV |
| 11 | Documentation updated: README, docs/RUNBOOK.md, CHANGELOG | done | README, docs/RUNBOOK.md, CHANGELOG |

## Do not touch

- The groups: no new group (tab) without the owner's permission. New channels go into the existing country groups.
- The address of `evtv.m3u` (the TV app reads it), the channel names, their order and the group names.
- Channels that play today, until step 8 has passed.

## Checks

- After every change: unique links, all channels present, file identical on GitHub.
- Step 8 passed before the schedule may change the real playlist.

## Open items

- All 90 channels were tested on 2027-01-01 from the owner's Mac on the same network as the TV, without VPN. Keep the VPN off for such tests: with it izone.az does not answer.
- Decided 2027-01-02: silent remote install of the TV app (ADB and a VPN on the stick) is not wanted by the owner. New versions come through the app's own question: Update now, then Install. Before the next release: test installing it over the older version on the virtual Android TV 11, this was never tested.
- Waits for the owner (2027-01-02): MTV Azərbaycan is shown again for a test in Channelbox EV on the TV. Plays: keep it and take its link out of `bad_links`. Does not: hide it again. What is known: MTV Azərbaycan does not play anywhere: its video (1080i) has no full start picture (IDR frame), so players never begin. Other forms of the same stream do not play either, and no other open link is known. Hidden since 2027-01-01, its two known links are in `bad_links`.
- Baku TV: the server cuts the end of its playlist, so the newest piece cannot be loaded. To be checked on the TV.
- TRT 1 and TRT Avaz: playlist and video arrive, but the browser did not play them. To be checked on the TV. A working second link for TRT 1 is in `BACKUP-LINKS.md`.
- To be checked on the TV: sound of CBC and TRT Belgesel, NOW TV without freezing, TV8.
- Run of 2027-01-01 18:58 to 20:19: TRT Çocuk replaced (403), Halk TV hidden (stood still: 49% from Azerbaijan, 268 of 300 seconds frozen at GitHub). At 20:20 Halk TV played normally on the home network, so it should come back by itself: to be checked.
- TV8 freezes at GitHub. On the home network it played for 4 minutes like the other links beside it. The two TV8 links of izone.az were not better (`tv8hd` stopped 6 times), so the link stays.
- Xəzər TV stops about 1 minute every 5 minutes on the TV (fault of the server operativmm.az, see CHANGELOG 2027-01-01). It stays in the list for now. Wide search on 2027-01-01 (web, 257 public playlist files, the channel's own site), every open link tried on the home network: no working one. The official stream is `xezer.tvstream.az`, it plays on xezerxeber.az/az/live but answers 403 without that site. Sending a false site address would get around the owner's block, so it is not used; it needs the owner's permission. At 21:50 all 24 open links found anywhere were played on the home network, servers with a bare IP address too: only the present one plays. Searched again at 21:45, also the playlists updated that day and the second izone.az server: the same links only. Dead or refused: izone.az (both servers: no start picture and no start mark in the video, like MTV Azərbaycan, and the TV app has no setting for such streams), str.yodacdn.net (403 or 404), xezerxeber.az/stream (410), mediabay, canlitv, etvserver, livetv.az, tvcdn. `stream8.cinerama.uz/1455` opens, but shows an advertisement and is not this channel.
- Antenna for the local channels: declined by the owner on 2027-01-01, only IPTV will be used.
- Xəzər TV, two ways around the fault of its server (the link is open, only its TARGETDURATION of 100 is wrong). (1) Works by the code of the TV app, to be checked on the TV: hold OK, "Pause live TV", wait about a minute, "Resume". The app then records by itself and looks for new pieces at least every 6 seconds. Lasts up to 2 hours or until about 500 MB of storage are left, has to be repeated each time. (2) Proposed, not approved: a small free Cloudflare Worker that hands out the same playlist with the right number. The video still comes straight from the server. Needs a free Cloudflare account of the owner; about 12,000 requests a day at most, the free limit is 100,000. To be checked: whether the server answers Cloudflare, whether the address opens at the parents' home, whether the freezing stops.
- Other ways for Xəzər TV without Cloudflare, proposed 2027-01-01, not approved: (a) ask the author of Channelbox (open source, GPLv3, github.com/Axon07/Channelbox) to cap the reload time of live playlists and to accept video without IDR frames; free, time not known. (b) An own build of Channelbox with these two changes: also lets MTV Azərbaycan play by the documentation of ExoPlayer, but the app has to be installed again once on the TV and its updates are then ours. The newest version (2026-12-19) does not contain either change.
- The check cannot see a missing start picture or a cut playlist yet.
- Biznes TV sends only sound, no picture. Hidden since 2027-01-01, comes back when a picture arrives or another link is found.
- The automatic repair of a silent and of a dead channel was tested with the old links of CBC, MTV Azərbaycan and TV8: all three found and replaced.
- The schedule has not started a run by itself yet (04:17, 10:17 and, after the times were changed at 10:49, 11:23 and 17:23 on 2027-01-01 were missed, state at 18:06). All runs so far were started by hand, the last one at 11:30, finished 12:51 without errors. At 18:06 the timer was waiting as planned (since 12:58), so no run was started by hand: that would start its 6 hours again. Seen by the daily task of 2027-01-02: the timer started the check of 2027-01-02 02:20 by itself, 6 hours after it was set, and GitHub's schedule started one at 04:47. Both finished without errors.
- Confirmed 2027-01-01: the TV app took the new list by itself, without a manual reload.
- To come closer to paid TV services: (1) film channels, done, (2) more news, children's, documentary and series channels, done 2027-01-01, (3) a TV guide for Azerbaijani and Russian channels, proposed, not approved yet. Not possible for free: paid sport and film channels, archive of all channels, a film library. No film links without permission of the owner.
- First real run: finished 2027-01-01 00:44 in Baku, 6 Issues opened. The one for НТВ was an error of the check, fixed. İctimai TV and ATV Azərbaycan froze on New Year's night, to be seen in the next runs. The scheduled runs at 04:17 and 10:17 did not start (the second looked at until 10:50). The cause is not known: the workflow is active, the syntax is right, runs by hand work. Schedule moved to other times on 2027-01-01, the first one at 11:23 did not start either.
- Old test branches `test/check`, `test/stream-check`, `test/film` can be deleted by the owner.
- Freezing caused by the TV box or its Wi-Fi cannot be seen by this system.
- The common project files (STATUS, DECISIONS, KNOWLEDGE, AGENTS, hooks) are not installed here. This repo is public, so this waits for a decision.
