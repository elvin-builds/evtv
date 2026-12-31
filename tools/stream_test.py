"""Read-only stream test: which link of a channel plays without freezing, and does it open in Azerbaijan?

1. Watch test (from the GitHub server): follows each stream like a player and counts freezes.
2. Azerbaijan test (Globalping public probes): opens the playlist and the newest video segment,
   and measures packet loss to the server.
It never changes the playlist. Results: results.json and results.md.
"""
import json, re, sys, threading, time, urllib.error, urllib.parse, urllib.request

CHANNELS = {
    "NOW TV": {
        "turknet auto": "https://uycyyuuzyh.turknet.ercdn.net/nphindgytw/nowtv/nowtv.m3u8",
        "turknet 720p": "https://uycyyuuzyh.turknet.ercdn.net/nphindgytw/nowtv/nowtv_720p.m3u8",
        "turknet 480p": "https://uycyyuuzyh.turknet.ercdn.net/nphindgytw/nowtv/nowtv_480p.m3u8",
    },
    "Show TV": {
        "turknet auto": "https://rmtftbjlne.turknet.ercdn.net/bpeytmnqyp/showtv/showtv.m3u8",
        "daion": "https://ciner.daioncdn.net/showtv/showtv.m3u8?app=showtv_web",
        "izone": "http://flussonic.izone.az:80/showtv/index.m3u8",
    },
}
MINUTES = float(sys.argv[1]) if len(sys.argv) > 1 else 10
AZ_ROUNDS = 4
START_BUFFER = 6.0  # seconds of video before the simulated player starts
UA = {"User-Agent": "Mozilla/5.0 (Linux; Android 9) ExoPlayer"}
API = "https://api.globalping.io/v1/measurements"


def get(url, timeout=15):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout) as r:
        return r.read(), r.geturl()


def best_variant(text, base):
    """URL of the highest-bandwidth variant, or None if this is already a media playlist."""
    best, lines = None, text.splitlines()
    for i, line in enumerate(lines):
        if line.startswith("#EXT-X-STREAM-INF"):
            m = re.search(r"[:,]BANDWIDTH=(\d+)", line)
            uri = next((x for x in lines[i + 1:] if x and not x.startswith("#")), None)
            if uri and (best is None or int(m[1] if m else 0) > best[0]):
                best = (int(m[1] if m else 0), urllib.parse.urljoin(base, uri))
    return best[1] if best else None


def segments(text, base):
    """[(sequence, seconds, url)] of a media playlist."""
    m = re.search(r"#EXT-X-MEDIA-SEQUENCE:(\d+)", text)
    seq, dur, out = int(m[1]) if m else 0, 0.0, []
    for line in text.splitlines():
        if line.startswith("#EXTINF:"):
            dur = float(re.match(r"#EXTINF:([\d.]+)", line)[1])
        elif line and not line.startswith("#"):
            out.append((seq, dur, urllib.parse.urljoin(base, line)))
            seq += 1
    return out


def watch(url, res):
    """Simulated player: buffer grows with every segment and drains in real time."""
    res.update(opened=False, freezes=0, frozen_s=0.0, errors=0, segments=0, video_s=0.0, missed=0)
    try:
        body, base = get(url)
        media = best_variant(body.decode("utf-8", "replace"), base) or url
    except Exception as e:
        res["error"] = f"{type(e).__name__}: {e}"[:120]
        return
    end, last, buf, playing, frozen_at = time.time() + MINUTES * 60, None, 0.0, False, None
    size = load = 0.0
    clock = time.time()

    def drain():
        nonlocal buf, clock, playing, frozen_at
        now = time.time()
        if playing:
            buf -= now - clock
            if buf <= 0:
                res["freezes"] += 1
                playing, frozen_at, buf = False, now + buf, 0.0
        clock = now

    while time.time() < end:
        try:
            body, base = get(media)
            segs = segments(body.decode("utf-8", "replace"), base)
            new = segs[-3:] if last is None else [s for s in segs if s[0] > last]
            if last is not None and new and new[0][0] > last + 1:
                res["missed"] += new[0][0] - last - 1
            for seq, dur, u in new:
                t = time.time()
                data, _ = get(u, 30)
                load += time.time() - t
                size += len(data)
                drain()
                last, buf = seq, buf + dur
                res["opened"], res["segments"] = True, res["segments"] + 1
                res["video_s"] = round(res["video_s"] + dur, 1)
                if not playing and buf >= START_BUFFER:
                    playing = True
                    if frozen_at:
                        res["frozen_s"] = round(res["frozen_s"] + time.time() - frozen_at, 1)
                        frozen_at = None
        except Exception as e:
            res["errors"] += 1
            res["error"] = f"{type(e).__name__}: {e}"[:120]
        drain()
        time.sleep(1.5)
    if frozen_at:
        res["frozen_s"] = round(res["frozen_s"] + time.time() - frozen_at, 1)
    if res["video_s"]:
        res["mbps"] = round(size * 8 / res["video_s"] / 1e6, 1)
        res["load_ratio"] = round(load / res["video_s"], 2)  # below 1 = loads faster than it plays


def globalping(payload):
    req = urllib.request.Request(API, json.dumps(payload).encode(), {"Content-Type": "application/json", "User-Agent": "evtv-stream-test (github.com/elvin-builds/evtv)"})
    with urllib.request.urlopen(req, timeout=30) as r:
        mid = json.load(r)["id"]
    for _ in range(40):
        time.sleep(1.5)
        with urllib.request.urlopen(urllib.request.Request(f"{API}/{mid}", headers={"User-Agent": "evtv-stream-test"}), timeout=30) as r:
            d = json.load(r)
        if d["status"] != "in-progress":
            break
    return mid, d["results"]


def az_get(url, where):
    p = urllib.parse.urlsplit(url)
    req = {"method": "GET", "path": p.path or "/", "host": p.hostname}
    if p.query:
        req["query"] = p.query
    return globalping({"type": "http", "target": p.hostname, "locations": where, "measurementOptions": {
        "protocol": p.scheme.upper(), "port": p.port or (443 if p.scheme == "https" else 80), "request": req}})


def az_round(url, out):
    """Same probes open the playlist, the media playlist and the newest segment."""
    where, step = [{"country": "AZ", "limit": 3}], "playlist"
    for _ in range(3):
        where, results = az_get(url, where)
        body = None
        for r in results:
            x, t = r["result"], r["result"].get("timings") or {}
            out.append({"step": step, "city": r["probe"]["city"], "network": r["probe"]["network"], "code": x.get("statusCode"),
                        "ttfb": t.get("firstByte"), "total": t.get("total"), "note": None if x.get("statusCode") else (x.get("rawOutput") or "")[:100]})
            if x.get("statusCode") == 200 and body is None:
                body = x.get("rawBody") or ""
        if step == "segment" or not body:
            return
        nxt = best_variant(body, url)
        if nxt:
            url = nxt
            continue
        segs = segments(body, url)
        if not segs:
            out.append({"step": step, "code": None, "note": "no segments in playlist: " + body[:80]})
            return
        url, step = segs[-1][2], "segment"


def az_loss(host):
    _, results = globalping({"type": "ping", "target": host, "locations": [{"country": "AZ", "limit": 5}], "measurementOptions": {"packets": 16}})
    return [{"network": r["probe"]["network"], **{k: (r["result"].get("stats") or {}).get(k) for k in ("loss", "avg", "max")}} for r in results]


def main():
    data = {"started_utc": time.strftime("%Y-%m-%d %H:%M", time.gmtime()), "minutes": MINUTES, "links": [], "ping": {}}
    threads = []
    for ch, links in CHANNELS.items():
        for name, url in links.items():
            row = {"channel": ch, "link": name, "url": url, "watch": {}, "az": []}
            data["links"].append(row)
            threads.append(threading.Thread(target=watch, args=(url, row["watch"])))
    for t in threads:
        t.start()
    for host in sorted({urllib.parse.urlsplit(r["url"]).hostname for r in data["links"]}):
        try:
            data["ping"][host] = az_loss(host)
        except Exception as e:
            data["ping"][host] = str(e)[:120]
    for n in range(AZ_ROUNDS):
        t0 = time.time()
        for row in data["links"]:
            try:
                az_round(row["url"], row["az"])
            except urllib.error.HTTPError as e:
                row["az"].append({"step": "api", "code": None, "note": f"{e.code} {e.read()[:150]!r}"})
            except Exception as e:
                row["az"].append({"step": "api", "code": None, "note": f"{type(e).__name__}: {e}"[:150]})
        if n < AZ_ROUNDS - 1:
            time.sleep(max(0, MINUTES * 60 / AZ_ROUNDS - (time.time() - t0)))
    for t in threads:
        t.join()
    json.dump(data, open("results.json", "w"), indent=1, ensure_ascii=False)
    md = [f"Test {data['started_utc']} UTC, {MINUTES:g} min", "",
          "| Channel | Link | Freezes | Frozen s | Mbit/s | Load ratio | Errors | AZ playlist OK | AZ segment OK | AZ segment ms (max) |", "|---|---|---|---|---|---|---|---|---|---|"]
    for r in data["links"]:
        w = r["watch"]
        ok = lambda s: "{}/{}".format(sum(a["code"] == 200 for a in r["az"] if a["step"] == s), sum(a["step"] == s for a in r["az"]))
        times = [a["total"] for a in r["az"] if a["step"] == "segment" and a.get("total")]
        md.append(f"| {r['channel']} | {r['link']} | {w['freezes'] if w['opened'] else 'not opened'} | {w['frozen_s']} | {w.get('mbps', '')} | {w.get('load_ratio', '')} | {w['errors']} | {ok('playlist')} | {ok('segment')} | {max(times) if times else ''} |")
    md += ["", "Ping from Azerbaijan: " + json.dumps(data["ping"], ensure_ascii=False)]
    open("results.md", "w").write("\n".join(md) + "\n")
    print("\n".join(md))


main()
