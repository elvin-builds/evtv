# evtv

## Overview

A small TV playlist (M3U): 55 channels from Azerbaijan, Turkey and Russia, plus 11 backup links.
It contains only links to streams run by others. No video is stored here, and no logins or tokens.

Playlist URL for the TV app:

    https://raw.githubusercontent.com/elvin-builds/evtv/main/evtv.m3u

## Groups

| Group | Entries | Meaning |
|---|---|---|
| Əsas kanallar | 18 | most popular channels, repeated from the groups below |
| Azərbaycan | 21 | main list |
| Türkiyə | 23 | main list, music channels at the end |
| Rusiya | 7 | main list |
| Yoxlanacaq | 4 | not confirmed yet, to be checked in Baku |
| Ehtiyat | 11 | second link for channels of the main list |

## Changing a channel

1. Open `evtv.m3u` on GitHub and press the pencil icon.
2. Replace only the link under the channel name, then commit. If the channel is also in Əsas kanallar, change it there too and keep `#fav` at the end of that link: without it the app drops the repeated channel.
3. Reload the playlist in the TV app. If the channel plays, it worked.
4. To undo, restore the old link from the file history.

Changes are listed in [CHANGELOG.md](CHANGELOG.md).
