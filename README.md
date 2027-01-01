# evtv

## Overview

A small TV playlist (M3U): 90 channels from Azerbaijan, Turkey and Russia.
Second links are in [BACKUP-LINKS.md](BACKUP-LINKS.md) and do not show up in the TV app.
It contains only links to streams run by others. No video is stored here, and no logins or tokens.

Playlist URL for the TV app:

    https://raw.githubusercontent.com/elvin-builds/evtv/main/evtv.m3u

## Groups

| Group | Entries | Meaning |
|---|---|---|
| Əsas kanallar | 30 | most popular channels and all music channels, repeated from the groups below |
| Azərbaycan | 23 | main list |
| Türkiyə | 46 | main list, music channels at the end |
| Rusiya | 21 | main list |

## Architecture

| File | Purpose |
|---|---|
| `channels.json` | the channel list, the only file to edit by hand |
| `evtv.m3u` | built from `channels.json`, read by the TV app |
| `tools/playlist.py` | builds `evtv.m3u` |
| `tools/check.py` | checks all links, finds and tests new ones, updates the playlist |
| `.github/workflows/check.yml` | runs the check every 6 hours |
| `.github/workflows/timer.yml` | starts the next check 6 hours after the last one began |
| `status.json` | what the last check knows about each channel |
| `BACKUP-LINKS.md` | second links, new candidates and replaced links |

How a check works:

1. Every link is opened from test points in Azerbaijan ([Globalping](https://globalping.io)) and watched for 5 minutes from the GitHub server, which counts freezes.
2. It also looks whether the link carries a picture and sound.
3. A suspect is checked 2 more times within about an hour.
4. If it stays bad, links with exactly the same channel name are taken from `BACKUP-LINKS.md` and open lists, and tested the same way.
5. The first link that opens in Azerbaijan and does not freeze goes into the playlist, and into the changelog.
6. If there is none, an Issue is opened. A channel that does not open, or has no sound or no picture, is hidden on the TV. A channel that freezes is also followed for 3 minutes from Azerbaijan: if its stream has stopped there too, it is hidden, otherwise it stays.
7. Hidden channels are checked in every run and links are still searched. When one works, the channel comes back to its old place and the Issue closes.

Limits: the check cannot see problems of the TV box or its Wi-Fi, freezes that happen only on the way to one home network, or whether a new link shows the right channel. Channels that open neither from Azerbaijan nor from GitHub are never changed.

### The TV app

`player/` holds our own build of [Channelbox](https://github.com/Axon07/Channelbox) (GPLv3), named **Channelbox EV**. It installs beside the original and does not replace it. Three faults of channels are bridged, every other channel is played as before:

| Fault of the channel | Example | What the app does |
|---|---|---|
| tells the player to look again after 100 seconds but lists only 60 seconds of video | Xəzər TV | looks again in time and keeps more in reserve |
| never sends a full start picture (IDR frame) | MTV Azərbaycan | starts from an ordinary I frame, only if nothing reached the decoder |
| its list of qualities does not name the sound | CBC (original link) | lets the player find the sound itself |

`.github/workflows/player.yml` takes the original source (`player/UPSTREAM`), applies `player/channelbox.patch`, runs all tests, plays test channels on Android 9 and 14 and, only if all passed, signs and publishes the release (`player/release.sh`).

## Getting started

Change a channel:

1. Edit its `url` in `channels.json`.
2. Run `python3 tools/playlist.py`. No other software is needed.
3. Commit `channels.json` and `evtv.m3u` together.
4. After 5 minutes reload the playlist in the TV app. If the channel plays, it worked.
5. To undo, revert the commit.

## Documentation

- [docs/RUNBOOK.md](docs/RUNBOOK.md): operations, recovery, troubleshooting
- [CHANGELOG.md](CHANGELOG.md): what changed and how to roll back
- [BRIEF.md](BRIEF.md): current task
