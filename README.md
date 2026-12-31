# evtv

## Overview

A small TV playlist (M3U): 55 channels from Azerbaijan, Turkey and Russia, plus 11 backup links.
It contains only links to streams run by others. No video is stored here, and no logins or tokens.

Playlist URL for the TV app:

    https://raw.githubusercontent.com/elvin-builds/evtv/main/evtv.m3u

## Groups

| Group | Entries | Meaning |
|---|---|---|
| Azərbaycan | 21 | main list |
| Türkiyə | 13 | main list |
| Türkiyə Musiqi | 10 | Turkish music channels |
| Rusiya | 7 | main list |
| Yoxlanacaq | 4 | not confirmed yet, to be checked in Baku |
| Ehtiyat | 11 | second link for channels of the main list |

## Changing a channel

1. Open `evtv.m3u` on GitHub and press the pencil icon.
2. Replace only the link under the channel name, then commit.
3. Reload the playlist in the TV app. If the channel plays, it worked.
4. To undo, restore the old link from the file history.

Changes are listed in [CHANGELOG.md](CHANGELOG.md).
