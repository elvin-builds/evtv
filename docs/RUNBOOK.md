# Runbook

## Operations

### Run the check now

- Purpose: do not wait for the next scheduled run (05:23, 11:23, 17:23, 23:23 in Baku; GitHub can start later).
- Check before: no run is in progress in the Actions tab.
- Steps: Actions, "Check and repair links", "Run workflow", branch `main`.
- How to know it worked: the run is green and its summary lists the channels. About 7 minutes when all is well, about 70 when a channel is bad.
- Rollback: not needed. If it changed a link, see "Put an old link back".

### Set or repair the timer

- Purpose: checks start by themselves every 6 hours, because GitHub's schedule is not reliable here.
- Check before: you are signed in as the owner of the repo.
- Steps: Settings, Environments, `every-6-hours` ("New environment" with exactly this name if it is missing), tick "Wait timer", enter 360, "Save protection rules". Then run "Check and repair links" once by hand.
- How to know it worked: in the Actions tab "Timer for the next check" shows "Waiting", and about 6 hours after the last check a new one starts.
- Rollback: disable the workflow "Timer for the next check".

### Add the Globalping token

- Purpose: 500 tests an hour instead of 250. From 2027-02-22 Globalping needs an account for tests of full links, so without a token the check cannot see Azerbaijan any more.
- Check before: a free account at https://dash.globalping.io (sign in with GitHub).
- Steps: create a token there. In this repo: Settings, Secrets and variables, Actions, "New repository secret", name `GLOBALPING_TOKEN`. Never write the token in a file, an Issue or a chat.
- How to know it worked: the first log line of the next run says "Globalping: token set, counted per user, 500 tests an hour".
- Rollback: delete the secret.

### Add a link by hand

- Purpose: give the check a new link to try.
- Check before: the link has no login or token, and the channel name is spelled as in `channels.json`.
- Steps: add a row to a table in `BACKUP-LINKS.md`: channel name first, link in one of the next columns.
- How to know it worked: when the channel is bad, the next run tests the link.
- Rollback: delete the row.

### Hide a channel or show it again by hand

- Purpose: take a channel that does not work off the TV without losing it, or bring one back before the check does.
- Check before: the channel really fails on the TV, or really works.
- Steps: in `channels.json` add `"hidden": {"reason": "does not play on the TV", "since": "YYYY-MM-DD"}` to the channel, or delete that field. If the check calls the link fine but the TV does not play it, add the link to `"bad_links": [...]`, otherwise the channel comes back with it. Run `python3 tools/playlist.py`, commit both files.
- How to know it worked: the channel is gone from, or back in, `evtv.m3u`. All other channels keep their numbers.
- Rollback: revert the commit.

### Make the signing key (once)

Purpose: Android installs a new version over the old one only if both carry the same signature.

1. Check before: Settings, Secrets and variables, Actions has no `APK_PASSWORD`.
2. In the password manager make a random password of at least 24 characters, item name `evtv APK_PASSWORD`. It is never written in the repo or in a chat.
3. Add it as repository secret `APK_PASSWORD`.
4. Actions, TV app, newest run, "Re-run failed jobs".

Worked if: `player/signing-key.enc` is in the repo and there is a release with `evtv.apk`. Rollback: delete the secret, the file and the release, only as long as the app is not on the TV. If the password is lost, later versions need an uninstall and a new install.

### Install the TV app

Check before: the release exists and the TV has about 50 MB free. The backup file of the original Channelbox is usually no way to take the settings over: without a file picker on the box each app reads only its own folder.

1. On the TV install "Downloader" (AFTVnews) from Google Play and allow it to install unknown apps.
2. Address: `github.com/elvin-builds/evtv/releases/latest/download/evtv.apk`. The Google TV app on a phone can type it.
3. Open Channelbox EV. The channels come by themselves: playlist, reload every 6 hours, buffer "Very large" and both start options are set (`EvDefaults.kt`). A choice made in Settings always wins.
4. After the test: Settings, Start-up & exit, "Permission to start by itself": allow it. Turn both start options off in the original Channelbox, otherwise both apps try to open.

Worked if: Xəzər TV plays 10 minutes without standing still. Rollback: open the original Channelbox, it stays as it was; remove Channelbox EV.

### New version of the TV app

1. Change the source: clone Channelbox at `player/UPSTREAM`, `git am player/channelbox.patch`, change, amend the commit, `git format-patch -1 --stdout > player/channelbox.patch`. For a newer original: rebase the commit and write the new commit id to `player/UPSTREAM`.
2. Raise `player/VERSION` and push. The workflow tests, signs and publishes.

Worked if: the run is green and the release is there. The app on the TV offers the update itself. Rollback: a higher version with the old patch, because Android does not install a lower version over a higher one.

### Compare one real channel in the old and the new player

Actions, TV app, "Run workflow", link of the channel. Result: lines `PLAY real` in the log of the job `real`, every 10 seconds, with the seconds both players stood still.

## Recovery

### Put an old link back

- Purpose: the check chose a wrong or worse link.
- Check before: the old link is in `BACKUP-LINKS.md`, "Replaced links".
- Steps: put it in `channels.json`, run `python3 tools/playlist.py`, commit both files. Delete the wrong link from `BACKUP-LINKS.md` if it is there.
- How to know it worked: after 5 minutes and a reload in the TV app the channel plays.
- Rollback: revert the commit.

### Stop the automatic changes

- Purpose: the check does something wrong.
- Check before: nothing.
- Steps: Actions, "Check and repair links", "...", "Disable workflow".
- How to know it worked: the workflow is shown as disabled. The playlist keeps working.
- Rollback: "Enable workflow".

## Troubleshooting

| What you see | Cause | What to do |
|---|---|---|
| Issue "No working link: ..." | the link is bad and no better one is known | add a link by hand, or wait for the daily search (new Issues: 3 days, older ones: Saturdays) |
| Issue "Automatic check stopped: too many bad channels" | usually the test service or the network of the run | run the check again. If it repeats, read the log |
| A channel does not play on the TV, the check says it is fine | TV box, Wi-Fi or home network | open the link in a phone browser on the same Wi-Fi |
| "Azerbaijan None (429 ...)" in the log | hourly test limit | nothing: the check waits for the next hour. If it repeats in every run, look whether the token is set |
| Issue "No working link", "has no sound" or "has no picture" in the log | the video or its list of qualities names no sound or no picture. The TV app believes that list | the check tries the direct link of the same stream by itself. By hand: open the link, use the address of the inner playlist, for example `.../tracks-v1a1/mono.m3u8` |
| Log says NO STEADY PLAYBACK, the TV stops for a minute every few minutes | the server tells the player to look for new pieces too rarely (TARGETDURATION too high) | the check searches another link. Only the owner of the stream can repair it |
| No runs any more | GitHub stops schedules after 60 days without a commit | the daily Claude task starts a run and looks for the cause. By hand: enable the workflow again |
| "Timer for the next check" failed with "wait timer is missing" | the environment has no wait timer | "Set or repair the timer" |
| No timer is waiting and no check is running | the chain is broken | run the check once by hand: it starts the timer again |
| Runs started by hand work, but no run with the event "schedule" appears | GitHub starts schedules late or leaves them out. Other users report the same, GitHub has not named a cause | change the minute in the `cron` line of `check.yml` and push, so GitHub reads the schedule again. Until it works, start runs by hand or leave it to the daily Claude task |
| The TV still has the old link | GitHub keeps files for 5 minutes, the app reloads every 6 or 12 hours | reload the playlist in the app |
