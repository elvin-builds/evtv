# Changelog

## 2027-01-02, MTV Azərbaycan back in the list for a test on the TV

- Agreed with the owner: shown again so it can be tried in Channelbox EV on the real stick. In the original Channelbox it still gives no picture. The link stays in `bad_links`, so the check does not bring it back by itself once it is hidden again.
- Verified: only this channel was added to `evtv.m3u`. To be checked on the TV: picture and sound for 1 to 2 minutes.
- Roll back: hide it again, see docs/RUNBOOK.md, "Hide a channel or show it again by hand".

## 2027-01-02, TV app 1.0.1: nothing to type on the TV

- Asked by the owner: a new install has the playlist, reload every 6 hours, buffer "Very large" and start after power-on and wake-up already set. What was chosen in Settings wins, a removed playlist does not come back. Android's permission to open by itself still has to be given by hand.
- New tests: `DefaultsTest`; `player/open-test.sh` installs the final APK, opens it without typing and checks that the first channel plays and Xəzər TV does not stand still for 3 minutes. It runs before the release and again with the file downloaded from the public address.
- Verified: the run of 2027-01-02 09:52 UTC: 89 unit tests, 15 device tests on Android 9 and 14, the open test with the final file and with the published file. The box at home is a **Xiaomi TV Stick 4K** (owner's photo; by mi.com Android TV 11, 2 GB), not the older stick with Android 9. So the same tests ran on a virtual Android TV 11 with 2 GB: 15 of 15 and the open test passed, 153 MB of memory in use. That emulator has no ARM, so it ran the same code built for its processor. It is now a fixed part of the workflow.
- Still to be checked on the real stick: Xəzər TV for 10 minutes, start after power-on, MTV Azərbaycan.
- Roll back: version 1.0.0 with these settings entered by hand.

## 2027-01-02, daily link search: one candidate for ТВ Центр

- `BACKUP-LINKS.md`: new candidate link for ТВ Центр, whose present link freezes. The playlist is not changed, the next check tests the link and uses it only if it passes.
- Searched without a new usable link: MTV Azərbaycan, Biznes TV, Halk TV, Xəzər TV. Found only the known links, links with expiring tokens, servers with a bare IP address, YouTube pages and links of paid services.
- Verified: the link is not in `channels.json` or `BACKUP-LINKS.md` yet, the check reads it from the table, `evtv.m3u` is unchanged. To be checked: whether it opens and shows the right channel.
- Roll back: delete the line in `BACKUP-LINKS.md`, section "Candidates".

## 2027-01-02, TV app 1.0.0 published

- Signing key made by the workflow and kept locked as `player/signing-key.enc`; release `v1.0.0` with `evtv.apk` (8.6 MB, signature checked, Android 5 and newer, ARM). Not on the TV yet.
- Roll back: see docs/RUNBOOK.md, "Install the TV app".

## 2027-01-02, own build of Channelbox against standing pictures

- New in `player/`: a patch for Channelbox (GPLv3), its tests, the workflow "TV app" and the release script. Not on the TV yet.
- Xəzər TV measured with the real link, 12 minutes, both players side by side on a virtual Android 14: the player as it was stood still 281 seconds in 7 stops, ours 0 seconds after the 4 seconds of opening. Besides the wrong number of 100 the server renews its list unevenly, once not for about 45 seconds. So the app looks again after 12 seconds at most and starts near the beginning of the list, to have a reserve.
- Also: channels without IDR frames start, and sound that the list of qualities does not name is found.
- Verified: all tests of Channelbox and the new ones, the playlists of all real channels (only Xəzər TV and the original CBC link may change), 13 playback tests on Android 14 and on Android 9. Limit: the software decoder of the virtual Android 9 stops on a channel without IDR frames, so MTV Azərbaycan has to be tried on the TV itself.
- Roll back: the original Channelbox stays on the TV; revert the commit.

## 2027-01-01, the result of a check is no longer lost when the repo changes meanwhile

- The run of 19:52 to 21:43 checked everything but could not save: the repo was edited during the run and both had changed the same lines. Nothing broke, the older result stayed.
- Now the save step joins both changes, builds `evtv.m3u` again from `channels.json` and tries up to 3 times.
- Verified: the same kind of conflict in a local copy. Roll back: revert the commit.

## 2027-01-01, the check now finds streams that stop every few minutes

- Reported from the TV: Xəzər TV plays about 5 minutes and then stands still for about 1 minute. The check had called it fine.
- Cause: its server tells the player to look for new pieces every 100 seconds (TARGETDURATION) while its playlist holds only 60 seconds of video. The player runs out of picture and waits. The check looked every 1.5 seconds, so it never ran out.
- New rule `unsteady()`: a live playlist with less video than one and a half times that waiting time "has no steady playback". The check then searches a new link. The channel is not hidden for this.
- Of the 90 channels only Xəzər TV has this fault (0.6 times), all others have 2.4 times or more.
- Backup links of ATV Azərbaycan, Xəzər TV, İdman TV and Dünya TV on izone.az moved to `bad_links`: their video has no full start picture (IDR frame), like MTV Azərbaycan, and would give a black screen.
- Verified: on the home network the picture of Xəzər TV stood still for most of 10 minutes although every piece arrived in time. The rule in a local test. To be checked: the next real run. No working second link for Xəzər TV is known.
- Roll back: revert the commit.

## 2027-01-01, automatic link repair

- Hidden on the TV: Halk TV, the link stands still and no better one is known. The search goes on.
- TRT Çocuk: old link does not open. New link from iptv-org: `https://tv-trtcocuk.medya.trt.com.tr/master.m3u8`.
- Verified: 3 checks within about an hour. A new link opened in Azerbaijan and did not freeze in the test. To be checked on the TV: that it is the right channel.
- Roll back: see docs/RUNBOOK.md, "Put an old link back".

## 2027-01-01, own timer for the check

- GitHub's schedule did not start one run since the repo was created (04:17, 10:17 and 11:23 missed). Other owners of new accounts and repos report the same.
- New workflow `timer.yml`: every check starts a timer when it begins, and 6 hours later the timer starts the next check. The waiting is a "Wait timer" of the environment `every-6-hours`, which uses no server time. The `cron` line stays as a second way, and the daily Claude task as a third.
- If the wait timer is missing, nothing is started, so checks can never follow each other without a pause.
- Verified: without the wait timer the workflow stops with a clear message. The owner set the 360 minutes: the timer waits, and a new timer replaces the old one. To be checked: the first start by the timer, 2027-01-01 about 19:00 in Baku.
- Roll back: delete `.github/workflows/timer.yml` and the job `timer` in `check.yml`.

## 2027-01-01, freezing is checked from Azerbaijan too

- GitHub's servers are abroad, so local channels looked frozen there while they played well in Baku. Now a channel that freezes at GitHub is also followed for about 3 minutes from a test point in Azerbaijan: do new pieces keep coming, and do they load?
- Local channels that move on normally are no longer called bad. Turkish and Russian channels still get a better link when they freeze at GitHub.
- A stream that has stopped in Azerbaijan as well counts as "stands still": a new link is searched, and without one the channel is hidden. A hidden channel comes back only if its stream moves on.
- Verified from Azerbaijan on 10 links: AzTV, ATV Azərbaycan, CBC, Baku TV, Kanal S, APA TV and Kəpəz TV moved on 94 to 100% of the time with every piece loading. The old NOW TV link missed 2 of 6 playlists and was not called healthy. Stopped streams only in a local test.
- Not possible: counting freezes from Azerbaijan like a player, because a test point reads only 10 KB at a time. About 15 tests per channel.
- Roll back: revert the commit.

## 2027-01-01, channels that do not work are hidden and come back by themselves

- Approved by the owner: the TV list holds only working channels. A channel that does not open, or has no sound or no picture, and for which no better link is found, is hidden on the TV. It stays in `channels.json` with `hidden`, is checked in every run, and links for it are still searched. When a link works it comes back to its old place and number. No group is added.
- Freezing does not hide a channel. Measured on the home network: AzTV, ATV Azərbaycan, Kanal S, APA TV and Kəpəz TV played 55 to 58 of 57 seconds there, although they freeze when watched from GitHub.
- `bad_links` of a channel: links that were seen failing on the TV. The check never takes them again.
- Hidden now: MTV Azərbaycan (does not play on the TV) and Biznes TV (no picture). 88 channels are shown.
- Verified: 8 cases in a local test (hide, stay hidden, come back with the old link, come back with a new link, freezing, 12 hidden at once, too many bad at once, no answer from the test points). To be checked: the first real run.
- Roll back: revert the commit, or delete `hidden` in `channels.json` and run `python3 tools/playlist.py`.

## 2027-01-01, NOW TV and TRT Belgesel: new links after a test on the home network

- The earlier test from the owner's Mac went through a VPN, so izone.az looked closed. Repeated without the VPN, on the network of the TV, with sound and picture measured for all 90 channels.
- NOW TV: now from izone.az, 1080p with sound. The old link lost 56 seconds in 4 minutes, the other five streams running at the same time lost about 25. The old link is in `BACKUP-LINKS.md`.
- TRT Belgesel: inner link of the same stream. The old one had no sound in the browser.
- CBC: confirmed, the old link gives picture without sound, the new one gives both.
- Verified: 3 minutes of CBC, NOW TV and TRT Belgesel from izone.az, 34 pieces each, none missing, damaged or slow. The Mac's own video decoder stopped on CBC and NOW TV after a while. To be checked on the TV.
- Roll back: revert the commit.

## 2027-01-01, schedule moved, two new candidate links

- No run was ever started by the schedule: 04:17 and 10:17 in Baku did not happen, runs by hand worked. The workflow is active and the syntax is right. Other GitHub users report the same, the cause is not known.
- The check now starts at 05:23, 11:23, 17:23 and 23:23 in Baku. The new time makes GitHub read the schedule again and is further from the full hour, when GitHub is busiest.
- Candidates added to BACKUP-LINKS.md: APA TV (link from its own website) and AzTV. Nothing usable was found for Kanal S and Kəpəz TV: the links in public lists are the current one, a bare IP address, relays, or a Turkish channel with the same name.
- Verified: the check reads both candidates, the playlist is unchanged. Not verified yet: a run started by the schedule, and whether the candidates play.
- Roll back: revert the commit.

## 2027-01-01, TV8, CBC and MTV Azərbaycan repaired, the check now looks for sound and picture

- Reported from the TV: CBC without sound, TV8 and MTV Azərbaycan do not play. The check had called all three fine.
- CBC and MTV Azərbaycan: their video holds sound (MP2), but the list of qualities does not name it. The TV app most likely believes that list and leaves the sound out. Now the playlist uses the inner link of the same stream, without that list.
- TV8: the list opened but the video pieces answered 401. New link on another server.
- The check now finds channels without sound or without picture, and tries the inner link of a silent stream by itself.
- When the hourly limit of the test points is used up, the check waits for the next hour. Before, it skipped those channels and they looked fine. The report now names every channel that was not tested.
- Verified: video pieces of all three new links arrive in Azerbaijan. TV8 played on a computer in Baku with picture, logo and sound. The new check found by itself that Biznes TV has no picture. A test run with the old links found CBC, MTV Azərbaycan (no sound) and TV8 (does not open) by itself, chose the same new links, and waited correctly for the hourly limit. Not verified yet: sound of CBC on the TV.
- Roll back: revert the commit.

## 2027-01-01, real video test for links that GitHub cannot open

- MTV Azərbaycan did not play on the TV although the check called it fine. For links that do not open from GitHub the check only looked whether the playlist opens in Azerbaijan, not whether video arrives.
- Now a test point in Azerbaijan also loads a piece of video and looks 40 seconds later for new pieces.
- Verified on 12 channels: 11 deliver video, TV8 does not (its video pieces answer 401). MTV Azərbaycan does deliver video in Azerbaijan, so its cause on the TV is still open.
- Roll back: revert the commit.

## 2027-01-01, Issues are closed again, daily health check

- Fixed: the check did not find its own Issues, so it opened them twice and never closed the solved ones.
- The daily Claude task now also looks at the runs of the check, starts one when 12 hours passed without success, repairs errors, and tells the owner which links changed. It never changes channels or groups.
- Verified: the new logic in a local test, the real Issues in the next run.
- Roll back: revert the commit. The daily task is turned off in Claude.

## 2027-01-01, 29 more channels

- Added news, sport, children's, documentary, film, series and music channels: 2 Azerbaijani, 14 Turkish, 13 Russian. 90 channels in all. The 3 new music channels are also in "Əsas kanallar".
- Fixed in the check: some servers, such as НТВ, always send compressed answers. They were read as broken and counted as freezing.
- The first look at each channel now asks 1 test point in Azerbaijan instead of 2, and 6 if that one fails, to stay under the hourly limit with more channels.
- Verified: 8 minutes without freezing and opened in Azerbaijan, all of them. Picture and logo seen for most. To be checked on the TV: 24 TV, TGRT Haber, A Para, Power Love, Power Dance, Number 1 Dance.
- Not added: CNN Türk, A News, Tele 1, РБК, TRT 3 (did not open), Мир 24, Известия, Большая Азия (freezing), Москва 24 (test picture only), Bi Kanal (black picture), Ayaz TV and TRT Diyanet Çocuk (no picture seen).
- Roll back: revert the commit.

## 2027-01-01, film channels

- Added to "Türkiyə": TV8, TV4, A2, 360, Kanal 7, CNBC-e. Added to "Rusiya": Смотрим 100% Сериал. No separate group.
- Verified: all open in Azerbaijan. An 8 minute test had no freezing on TV4, A2, 360, CNBC-e and one stop of under a second on Смотрим 100% Сериал. TV8 and Kanal 7 cannot be watched from GitHub: to be checked on the TV.
- Roll back: revert the commit.

## 2027-01-01, daily link search

- The Claude search for new links runs every day at 10:39 in Baku instead of once a week, and only when there is an open Issue.
- Verified: the schedule was saved. The first run is to be checked.
- Roll back: turn the scheduled task off in Claude. The automatic check keeps working without it.

## 2027-01-01, Globalping token

- The secret `GLOBALPING_TOKEN` was added. Each check now prints whether the token is used, never the token itself.
- Verified: accepted by Globalping, 500 tests an hour.
- Roll back: delete the secret, the check then works with 250 tests an hour until 2027-02-22.

## 2026-12-31, automatic link check and repair

- New: `tools/check.py` and the workflow "Check and repair links", every 6 hours. It checks all links, replaces bad ones and opens an Issue when no working link is known.
- The channel list is now in `channels.json`. `evtv.m3u` is built from it with `tools/playlist.py` and did not change.
- New: `docs/RUNBOOK.md`.
- Verified: test runs on the branch `test/check` with all 54 channels. A dead test link was found and replaced, freezing of NOW TV was found in every check.
- Roll back: disable the workflow, see docs/RUNBOOK.md, "Stop the automatic changes".

## 2026-12-31, new link for Show TV

- Show TV did not play on the TV in Baku. Its link moved from `turknet.ercdn.net` to `ciner.daioncdn.net`, in both groups.
- Verified: a 10 minute test (branch `test/stream-check`) had no freezes on the new link, against 2 on the old one. The new link opened from all test points in Azerbaijan. Live picture seen. To be checked on the TV in Baku.
- NOW TV: the same test had 2 to 3 freezes in 10 minutes, because `turknet.ercdn.net` often does not answer in time. No better link found yet, so its link did not change.
- Roll back: restore the previous version of `evtv.m3u` from the file history.

## 2026-12-31, all music channels in the main group

- Group "Əsas kanallar" now has all 11 music channels: 9 added (TRT Müzik, Dream Türk, Power Türk Akustik, Power Türk Slow, Power Türk Taptaze, Number 1 Aşk, Number 1 TV, Power TV, MTV Azərbaycan). They also stay in their country groups.
- Verified: file format and number of entries. MTV Azərbaycan is still to be checked in Baku.
- Roll back: restore the previous version of `evtv.m3u` from the file history.

## 2026-12-31, checked channels merged into Turkey

- Habertürk, TRT Belgesel and TRT Çocuk moved to the group "Türkiyə". Group "Yoxlanacaq" removed.
- ATV Türkiye removed: none of its links was confirmed in Baku.
- Verified: the three links played on the TV in Baku; file format and number of entries.
- Roll back: restore the previous version of `evtv.m3u` from the file history.

## 2026-12-31, backup links moved out, new links to check

- Group "Ehtiyat" removed from the playlist. Its 11 links are now in `BACKUP-LINKS.md`.
- Group "Yoxlanacaq": Habertürk was confirmed on the TV in Baku. The old links of ATV Türkiye, TRT Belgesel and TRT Çocuk did not play there and were replaced with 7 other links, numbered per channel.
- Verified: file format and number of entries. None of the 7 new links could be confirmed from outside Azerbaijan. To be checked in Baku.
- Roll back: restore the previous version of `evtv.m3u` from the file history.

## 2026-12-31, group renamed

- Group "Favorilər" is now "Əsas kanallar", so it is not confused with the built-in Favourites list of the app. Channels and order did not change.
- Verified: file format and number of channels.
- Roll back: restore the previous version of `evtv.m3u` from the file history.

## 2026-12-31, favourites

- New first group "Favorilər" with 18 popular channels. The same channels stay in their country groups.
- Music channels moved into the group "Türkiyə".
- The repeated links end in `#fav`, because Channelbox drops a second entry with the same link. The ending is not sent to the server.
- Verified: file format, and the handling of repeated links in the Channelbox source code. To be checked on the TV.
- Roll back: restore the previous version of `evtv.m3u` from the file history.

## 2026-12-31, music channels

- New group "Türkiyə Musiqi": TRT Müzik moved here, plus Kral Pop TV, Power Türk, Dream Türk, Power Türk Akustik, Power Türk Slow, Power Türk Taptaze, Number 1 Aşk, Number 1 TV, Power TV.
- Verified: live picture of all ten channels, seen from outside Azerbaijan. Sound was not checked.
- Roll back: restore the previous version of `evtv.m3u` from the file history.

## 2026-12-31, first version

- First version of `evtv.m3u`: 46 channels and 11 backup links, Turkish TV guide source.
- Verified: file format; live picture of 33 channels, seen from outside Azerbaijan. Sound was not checked.
- To be checked in Baku: groups "Yoxlanacaq" and "Ehtiyat", and ATV Azərbaycan, Kanal S, Baku TV, APA TV, Kəpəz TV, Mədəniyyət TV, ARB Günəş, CBC, MTV Azərbaycan.
- Roll back: restore the previous version of `evtv.m3u` from the file history.
