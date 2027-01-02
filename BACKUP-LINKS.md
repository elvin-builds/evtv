# Backup links

Second links for channels of the main list. They are kept here only, so they do not show up in the TV app.
If a channel stops playing, replace its link in `evtv.m3u` with the one below (steps in [README.md](README.md)).
To be checked: whether each link plays in Baku.

| Channel | Backup link |
|---|---|
| AzTV | `http://flussonic.izone.az:80/aztv/index.m3u8` |
| İctimai TV | `https://live.itv.az/itv.m3u8` |
| Space TV | `http://flussonic.izone.az:80/spacetv/index.m3u8` |
| ARB | `http://flussonic.izone.az:80/arb/index.m3u8` |
| Real TV | `http://flussonic.izone.az:80/realtv/index.m3u8` |
| ARB 24 | `http://flussonic.izone.az:80/arb24/index.m3u8` |
| CBC Sport | `http://erlyvideo.izone.az:80/cbcsporthd/index.m3u8` |
| TV8 | `http://flussonic.izone.az:80/tv8/index.m3u8` |
| NOW TV | `https://uycyyuuzyh.turknet.ercdn.net/nphindgytw/nowtv/nowtv.m3u8` |
| TRT 1 | `http://flussonic.izone.az:80/trt1/tracks-v1a1/mono.m3u8` |

## Candidates

Links found by the daily search. The check tests them when the channel is bad and uses one only if it passes.

| Channel | Link | Source | Date found | What was seen |
|---|---|---|---|---|
| APA TV | `http://rtmp.apa.tv/@pagroup!23.m3u8` | the channel's own website apa.tv, "Canlı yayım" | 2027-01-01 | Not opened: no browser in this run, and the page reader got no answer from the server. Picture and logo to be checked |
| AzTV | `https://az.tvstream.az/hls/stream9/index.m3u8` | public GitHub playlists, listed with a website address (referrer) that the TV app does not send | 2027-01-01 | Not opened: no browser in this run. May refuse to play without that address. Picture and logo to be checked |
| ТВ Центр | `https://stitch.teletarget.ru/vintera/tvcsd/index.m3u8` | public GitHub playlist iptv-org, listed there as "TV Centr", a spelling the check does not match; server of the online TV service Vintera, 576p | 2027-01-02 | Not opened: no browser in this run, and the network of this run does not allow the server. Picture and logo to be checked |

## Replaced links

Links the automatic check took out. They are tested again when the channel needs a new link.

| Channel | Link | Reason | Date |
|---|---|---|---|
| TRT Çocuk | `https://tv-trtcocuk.medya.trt.com.tr/master_720.m3u8` | does not open | 2027-01-01 |
