"""Checks every channel, finds a new link for the bad ones, tests it and updates the playlist.

A channel is bad when, in 3 checks within about one hour,
- its link did not open from any test point in Azerbaijan (Globalping), or
- it froze in at least 2 of the 3 checks (watched from the GitHub server).
A new link is used only if it opens in Azerbaijan and does not freeze.
See docs/RUNBOOK.md for operations and recovery.
"""
import argparse, gzip, json, os, re, subprocess, threading, time, urllib.error, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor

import playlist
from playlist import ROOT

API = "https://api.globalping.io/v1/measurements"
UA = {"User-Agent": "Mozilla/5.0 (Linux; Android 9) ExoPlayer"}
RAW = "https://raw.githubusercontent.com/"
LISTS = {c: [f"{RAW}iptv-org/iptv/master/streams/{c}.m3u"] for c in ("az", "tr", "ru")}
SHARED_LIST, SHARED_GROUPS = f"{RAW}Free-TV/IPTV/master/playlist.m3u8", {"Azerbaijan": "az", "Turkey": "tr", "Russia": "ru"}
PROXIES = (".onrender.com", ".workers.dev", ".vercel.app", ".herokuapp.com")  # private relays that work around a site's own links
MAX_BAD = 10          # more bad channels than this = the check itself is probably wrong, change nothing
MAX_CANDIDATES = 5    # new links tested per channel
HIDE = ("does not open", "has no sound", "has no picture", "stands still")  # a channel with one of these and no better link is hidden.
# Freezing alone does not hide: it is measured from GitHub, far away, and such a channel often plays well in Azerbaijan.
# az_flow() looks from Azerbaijan whether the stream itself has stopped ("stands still").
START_BUFFER = 6.0    # seconds of video before the simulated player starts
slots = threading.Semaphore(8)  # tests in Azerbaijan at the same time
SECRET_KEYS = {"st", "e", "exp", "expires", "token", "tkn", "sig", "sign", "signature", "hash", "hdnts", "hdnea", "auth", "key",
               "username", "user", "password", "pass", "wmsauthsign", "md5", "s", "t"}


# ---------- reading streams ----------

def get(url, timeout=15):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout) as r:
        body = r.read()
        return gzip.decompress(body) if body[:2] == b"\x1f\x8b" else body, r.geturl()  # some servers always compress


def variant(text, base, best=False):
    """URL of the smallest video variant (saves traffic) or the best one, None if this is already a media playlist."""
    found, lines = [], text.splitlines()
    for i, line in enumerate(lines):
        if line.startswith("#EXT-X-STREAM-INF"):
            m = re.search(r"[:,]BANDWIDTH=(\d+)", line)
            pixels = re.search(r"RESOLUTION=(\d+)", line)
            uri = next((x for x in lines[i + 1:] if x and not x.startswith("#")), None)
            if uri:
                found.append((bool(pixels), int(m[1]) if m else 0, urllib.parse.urljoin(base, uri)))
    found = [f for f in found if f[0]] or found  # a list can also hold a variant with sound only
    return (max if best else min)(found, key=lambda f: f[1])[2] if found else None


def segments(text, base, cut=False):
    """[(sequence, seconds, url)] of a media playlist. cut = the text ends early, so its last line is unusable."""
    m = re.search(r"#EXT-X-MEDIA-SEQUENCE:(\d+)", text)
    seq, dur, out, lines = int(m[1]) if m else 0, 0.0, [], text.splitlines()
    for line in lines[:-1] if cut else lines:
        if line.startswith("#EXTINF:"):
            m = re.match(r"#EXTINF:\s*([\d.]+)", line)
            dur = float(m[1]) if m else 0.0
        elif line and not line.startswith("#"):
            out.append((seq, dur, urllib.parse.urljoin(base, line)))
            seq += 1
    return out


SOUND = re.compile(r"mp4a|ac-3|ec-3|mp3|opus|flac", re.I)


def silent(text):
    """True if the list of qualities names formats but no sound. The TV app then plays the picture without sound."""
    named = re.findall(r'CODECS="([^"]*)"', text)
    return bool(named) and not any(SOUND.search(c) for c in named) and "TYPE=AUDIO" not in text


def unsteady(text):
    """True if the player is told to ask for new pieces less often than the playlist needs it.

    The TV app waits TARGETDURATION seconds between two looks at the playlist. If the playlist holds less video than
    about one and a half of that, the picture runs out and stands still until the next look, again and again.
    """
    target = re.search(r"#EXT-X-TARGETDURATION:([\d.]+)", text)
    pieces = [float(x) for x in re.findall(r"#EXTINF:([\d.]+)", text)]
    return bool(target and pieces) and "#EXT-X-ENDLIST" not in text and sum(pieces) < 1.5 * float(target[1])


def tracks(data):
    """What a piece of MPEG-TS video holds: a set of "picture" and "sound", or None if that cannot be read."""
    table, i = None, data.find(b"\x47")
    while 0 <= i and i + 188 <= len(data) and data[i] == 0x47:
        p = data[i:i + 188]
        i += 188
        pid, at = (p[1] & 31) << 8 | p[2], 4 + (1 + p[4] if p[3] & 32 else 0)
        if not p[1] & 64 or at >= 187 or pid not in (0, table):
            continue
        t = p[at + 1 + p[at]:]
        if len(t) < 12:
            continue
        if pid == 0:
            table = (t[10] & 31) << 8 | t[11]
            continue
        end, j, found = 3 + ((t[1] & 15) << 8 | t[2]) - 4, 12 + ((t[10] & 15) << 8 | t[11]), set()
        while j + 5 <= min(end, len(t)):
            if t[j] in (1, 2, 16, 27, 36):
                found.add("picture")
            elif t[j] in (3, 4, 15, 17, 129, 135):
                found.add("sound")
            j += 5 + ((t[j + 3] & 15) << 8 | t[j + 4])
        return found if end <= len(t) else None
    return None


def watch(url, minutes):
    """Simulated player: the buffer grows with every segment and drains in real time. Counts freezes."""
    res = {"opened": False, "freezes": 0, "frozen": 0.0, "lacks": None}
    try:
        body, base = get(url)
        top = body.decode("utf-8", "replace")
        media = variant(top, base) or url
        if silent(top):
            res["lacks"] = "sound"
    except Exception as e:
        return dict(res, error=f"{type(e).__name__}: {e}"[:100])
    end, last, buf, playing, frozen_at, clock, fails = time.time() + minutes * 60, None, 0.0, False, None, time.time(), 0

    def drain():
        nonlocal buf, clock, playing, frozen_at
        now = time.time()
        if playing:
            buf -= now - clock
            if buf <= 0:
                res["freezes"] += 1
                playing, frozen_at, buf = False, now + buf, 0.0
        clock = now

    while time.time() < end and not (fails >= 4 and not res["opened"]):
        try:
            body, base = get(media)
            text = body.decode("utf-8", "replace")
            segs = segments(text, base)
            if unsteady(text):
                res["lacks"] = res["lacks"] or "steady playback"
            if last is not None and segs and segs[-1][0] < last:
                last = None  # the server restarted its numbering
            for seq, dur, u in (segs[-3:] if last is None else [s for s in segs if s[0] > last]):
                try:
                    piece = get(u, 30)[0]
                except Exception:
                    try:
                        piece = get(u, 15)[0]
                    except Exception as e:  # skip a broken piece, like the TV app does
                        res["error"] = f"{type(e).__name__}: {e}"[:100]
                        last = seq
                        drain()
                        continue
                if not res["opened"] and (has := tracks(piece)) is not None:
                    if "picture" not in has:
                        res["lacks"] = "picture"
                    elif "sound" not in has and "TYPE=AUDIO" not in top:
                        res["lacks"] = "sound"
                drain()
                last, buf, res["opened"] = seq, buf + dur, True
                if not playing and buf >= START_BUFFER:
                    playing = True
                    if frozen_at:
                        res["frozen"] += time.time() - frozen_at
                        frozen_at = None
        except Exception as e:
            fails += 1
            res["error"] = f"{type(e).__name__}: {e}"[:100]
        drain()
        time.sleep(1.5)
    if frozen_at:
        res["frozen"] += time.time() - frozen_at
    res["frozen"] = round(res["frozen"], 1)
    return res


# ---------- test points in Azerbaijan ----------

class Unknown(Exception):
    """The test service gave no answer, so nothing is known about the link."""


def show_limit():
    """Prints whether the token is used. Never prints the token itself."""
    token = os.environ.get("GLOBALPING_TOKEN", "")
    head = {"User-Agent": "evtv (github.com/elvin-builds/evtv)", **({"Authorization": "Bearer " + token} if token else {})}
    try:
        with urllib.request.urlopen(urllib.request.Request(API.replace("measurements", "limits"), headers=head), timeout=20) as r:
            c = json.load(r)["rateLimit"]["measurements"]["create"]
        print(f'Globalping: token {"set" if token else "not set"}, counted per {c["type"]}, {c["limit"]} tests an hour, {c["remaining"]} left')
    except urllib.error.HTTPError as e:
        print(f'Globalping: token {"set" if token else "not set"}, refused with {e.code}')
    except Exception as e:
        print(f"Globalping: limit not read ({type(e).__name__})")


def globalping(url, where, waits=2):
    """HTTP test from the given places. When the hourly limit is used up it waits for the next hour."""
    p = urllib.parse.urlsplit(url)
    req = {"method": "GET", "path": p.path or "/"}
    if p.query:
        req["query"] = p.query
    payload = {"type": "http", "target": p.hostname, "locations": where, "measurementOptions": {
        "protocol": p.scheme.upper(), "port": p.port or (443 if p.scheme == "https" else 80), "request": req}}
    head = {"Content-Type": "application/json", "User-Agent": "evtv (github.com/elvin-builds/evtv)"}
    if os.environ.get("GLOBALPING_TOKEN"):
        head["Authorization"] = "Bearer " + os.environ["GLOBALPING_TOKEN"]
    try:
        with urllib.request.urlopen(urllib.request.Request(API, json.dumps(payload).encode(), head), timeout=30) as r:
            mid = json.load(r)["id"]
        for _ in range(30):
            time.sleep(1.5)
            with urllib.request.urlopen(urllib.request.Request(f"{API}/{mid}", headers=head), timeout=30) as r:
                d = json.load(r)
            if d["status"] != "in-progress":
                for x in d["results"]:
                    x["mid"] = mid  # pass it as "where" to use the same test points again
                return d["results"]
    except urllib.error.HTTPError as e:
        if e.code == 429 and waits:
            try:
                pause = int(e.headers.get("X-RateLimit-Reset") or 600)
            except ValueError:
                pause = 600
            print(f"Globalping: hourly limit used up, waiting {pause} s", flush=True)
            time.sleep(min(pause, 3600) + 5)
            return globalping(url, where, waits - 1)
        raise Unknown("hourly limit used up" if e.code == 429 else f"{e.code} {e.read()[-160:]!r}")
    except Exception as e:
        raise Unknown(f"{type(e).__name__}: {e}"[:120])
    raise Unknown("no result in time")


def az_check(url, points):
    """True = opens from at least one point in Azerbaijan, False = from none, None = unknown."""
    try:
        where, playlist_ok = [{"country": "AZ", "limit": points}], False
        for _ in range(2):
            good = [r for r in globalping(url, where) if r["result"].get("statusCode") == 200 and (r["result"].get("rawBody") or "").lstrip().startswith("#EXTM3U")]
            if not good:
                # The list of qualities opened but the next step did not: slow server, not a dead link.
                return (True, "slow") if playlist_ok else (False, f"0 of {points} points")
            playlist_ok = True
            body, cut, probe = good[0]["result"]["rawBody"], good[0]["result"].get("truncated"), good[0]["probe"]
            where = [{"country": "AZ", "asn": probe["asn"], "limit": 1}]
            nxt = variant(body, url)
            if not nxt:
                break
            url = nxt
        else:
            return True, "ok"
        return (True, "ok") if segments(body, url, cut) else (False, "empty playlist")
    except Unknown as e:
        return None, str(e)


def text_of(r):
    x = r["result"]
    body = (x.get("rawBody") or "").lstrip()
    return body if x.get("statusCode") == 200 and body.startswith("#EXTM3U") else ""


def az_live(url, points=6, tries=2, pause=40):
    """For links that cannot be watched from GitHub: does video really arrive in Azerbaijan, and does it move on?

    Uses one test point at a time: opens the playlist, loads a piece of video, waits, and looks for new pieces.
    Returns (True / False / None, note, what is missing: "sound" or None).
    """
    try:
        nets, notes, lacks = [], [], None
        for r in globalping(url, [{"country": "AZ", "limit": points}]):
            if text_of(r) and r["probe"]["asn"] not in nets:
                nets.append(r["probe"]["asn"])
        if not nets:
            return False, f"0 of {points} points", None
        for asn in nets[:tries]:
            r = globalping(url, [{"country": "AZ", "asn": asn, "limit": 1}])[0]
            same, media, body = r["mid"], url, text_of(r)
            nxt = variant(body, url) if body else None
            if silent(body):
                lacks = "sound"
            if nxt:
                media, r = nxt, globalping(nxt, same)[0]
                body = text_of(r)
            segs = segments(body, media, r["result"].get("truncated")) if body else []
            if body and not r["result"].get("truncated") and unsteady(body):
                lacks = lacks or "steady playback"
            if not segs:
                notes.append("no video in the playlist")
                continue
            code = globalping(segs[-1][2], same)[0]["result"].get("statusCode")
            if code not in (200, 206):
                notes.append(f"video piece answers {code}")
                continue
            time.sleep(pause)
            again = text_of(globalping(media, same)[0])
            new = segments(again, media, True) if again else []
            if not new:
                notes.append("playlist did not open again")
            elif (new[0][0], new[0][2]) == (segs[0][0], segs[0][2]):
                notes.append(f"picture stands still, nothing new in {pause} s")
            else:
                return True, "video arrives", lacks
        return False, "; ".join(notes), None
    except Unknown as e:
        return None, str(e), None


def moved(polls):
    """Share of real time that a live stream moved on. polls = [(time, media playlist, cut)]. None = cannot tell."""
    points = []
    for t, text, cut in polls:
        segs = segments(text, "", cut)
        if segs:
            points.append((t, segs[0][0], segs[-1][0], cut, sum(s[1] for s in segs) / len(segs)))
    if len(points) < 2 or points[-1][0] - points[0][0] < 60:
        return None
    a, b = points[0], points[-1]
    # A playlist that was cut shows only its start, so the start is compared then, otherwise the newest piece.
    steps = b[1] - a[1] if a[3] or b[3] else b[2] - a[2]
    if steps < 0:
        return None  # the server restarted its numbering
    return steps * (a[4] + b[4]) / 2 / (b[0] - a[0])


def az_flow(url, polls=6, pause=33):
    """Opens the playlist from one point in Azerbaijan for about 3 minutes: do new pieces keep coming, and do they load?

    Returns (True = moves on, False = stands still, None = cannot tell, note).
    """
    try:
        first = next((r for r in globalping(url, [{"country": "AZ", "limit": 6}]) if text_of(r)), None)
        if not first:
            return None, "does not open"
        r = globalping(url, [{"country": "AZ", "asn": first["probe"]["asn"], "limit": 1}])[0]
        same, media = r["mid"], variant(text_of(r), url) or url
        seen, missed, pieces = [], 0, []
        for n in range(polls):
            if n:
                time.sleep(pause)
            r = globalping(media, same)[0]
            body = text_of(r)
            if not body:
                missed += 1
                continue
            seen.append((time.time(), body, bool(r["result"].get("truncated"))))
            if n % 2 == 0 and (segs := segments(*[body, media, seen[-1][2]])):
                pieces.append(globalping(segs[-1][2], same)[0]["result"].get("statusCode") in (200, 206))
        share = moved(seen)
        note = f"moved {share:.0%} of the time, " if share is not None else "movement not clear, "
        note += f"{missed} of {polls} playlists missed, {pieces.count(False)} of {len(pieces)} pieces did not load"
        if missed > 1 or pieces.count(False) > 1:
            return False if missed >= polls - 1 or (pieces and not any(pieces)) else None, note
        return None if share is None else share >= 0.75, note
    except Unknown as e:
        return None, str(e)


# ---------- finding new links ----------

FOLD = str.maketrans("ıəşçğöü", "iescgou")


def norm(name):
    name = re.sub(r"[(\[].*?[)\]]", " ", name).casefold().replace("i̇", "i").translate(FOLD)
    return "".join(w for w in re.split(r"[^\w+]+", name) if w not in ("tv", "hd", "тв") or name.strip() in ("tv", "тв"))


def usable(url):
    """No logins, personal or expiring tokens, bare IP servers or other formats."""
    p = urllib.parse.urlsplit(url)
    keys = {k.lower() for k, _ in urllib.parse.parse_qsl(p.query, keep_blank_values=True)}
    return (p.scheme in ("http", "https") and ".m3u8" in p.path and "@" not in p.netloc and not keys & SECRET_KEYS
            and p.hostname and not p.hostname.endswith(PROXIES) and not re.fullmatch(r"[\d.]+", p.hostname) and not re.search(r"/(live|play|iptv)/[^/]+/[^/]+/", p.path))


def parse_list(text):
    """[(name, group, url)] of an m3u list. Entries that need special headers are skipped."""
    out, info, special = [], None, False
    for line in text.splitlines():
        if line.startswith("#EXTINF"):
            g = re.search(r'group-title="([^"]*)"', line)
            info, special = (line.rsplit(",", 1)[-1], g[1] if g else ""), "http-" in line
        elif line.startswith("#EXTVLCOPT"):
            special = True
        elif line.startswith("http") and info:
            if not special:
                out.append((*info, line.strip()))
            info = None
    return out


def candidates(ch, cache={}):
    """New links for a channel: own backup file first, then open lists of its country, exact names only."""
    names = {norm(n) for n in [ch["name"], *ch.get("aliases", [])]}
    found = []
    for line in (ROOT / "BACKUP-LINKS.md").read_text(encoding="utf-8").splitlines():
        cells = [c.strip(" `<>") for c in line.strip("| \n").split("|")]
        if line.startswith("|") and cells[0] == ch["name"]:
            found += [(c, "BACKUP-LINKS.md") for c in cells[1:] if c.startswith("http")][:1]
    for src in LISTS[ch["country"]] + [SHARED_LIST]:
        if src not in cache:
            try:
                cache[src] = parse_list(get(src, 30)[0].decode("utf-8", "replace"))
            except Exception as e:
                print("list not read:", src, e)
                cache[src] = []
        for name, group, url in cache[src]:
            if norm(name) in names and (src != SHARED_LIST or SHARED_GROUPS.get(group) == ch["country"]):
                found.append((url, src.split("/")[3]))
    if ch.get("test_backup"):
        found.insert(0, (ch["test_backup"], "BACKUP-LINKS.md"))
    bare = lambda u: u.split("://", 1)[-1].replace(":80/", "/")
    seen, out = {bare(ch["url"]), *map(bare, ch.get("bad_links", []))}, []  # bad_links: seen failing on the TV
    for url, src in found:
        if bare(url) not in seen and usable(url):
            seen.add(bare(url))
            out.append((url, src))
    host = urllib.parse.urlsplit(ch["url"]).hostname
    return sorted(out, key=lambda c: urllib.parse.urlsplit(c[0]).hostname == host)[:MAX_CANDIDATES]  # other servers first


# ---------- decision ----------

def froze(w):
    """One short stop is normal; two stops, or 5 seconds in all, is a freezing link."""
    return w["opened"] and (w["freezes"] >= 2 or w["frozen"] >= 5)


def verdict(rounds, known_az):
    """rounds = [(az, watch), ...]. Returns None (fine or cannot tell) or what is wrong."""
    az = [a for a, _ in rounds]
    if known_az and len(az) >= 3 and all(a is False for a in az):
        return "does not open"
    for what in ("picture", "sound", "steady playback"):
        if sum(w["lacks"] == what for _, w in rounds) >= 2:
            return f"has no {what}"
    if sum(froze(w) for _, w in rounds) >= 2:
        return "freezes"
    return None


def works(rounds):
    """A hidden channel comes back only if every check saw video with picture and sound arrive in Azerbaijan."""
    return len(rounds) >= 3 and all(az is True and not w["lacks"] for az, w in rounds)


def check_all(chs, points, minutes, results):
    """One round for the given channels; adds (az, watch) to results[name]."""
    def one(c):
        box = {}
        t = threading.Thread(target=lambda: box.update(watch(c["url"], minutes)))
        t.start()
        with slots:
            az, note = az_check(c["url"], points)
            if az is False and points < 6:  # some servers open only from a part of the networks
                az, note = az_check(c["url"], 6)
        t.join()
        if az and not box["opened"]:  # GitHub cannot watch it, so look from Azerbaijan whether video really arrives
            with slots:
                az, note, box["lacks"] = az_live(c["url"])
        results.setdefault(c["name"], []).append((az, box))
        print(f'{c["name"]}: Azerbaijan {az} ({note}), opened {box["opened"]}, freezes {box["freezes"]}, frozen {box["frozen"]} s{", NO " + box["lacks"].upper() if box["lacks"] else ""} {box.get("error", "")}', flush=True)
    with ThreadPoolExecutor(len(chs) or 1) as pool:
        list(pool.map(one, chs))


def suspect(res, known_az):
    az, w = res[-1]
    return (az is False and known_az) or w["lacks"] or (w["opened"] and w["freezes"] > 0)  # even one stop is worth a second look


def direct(url):
    """For a link that plays without sound: the same stream one step further, past the list that forgets the sound.

    The TV app believes that list. Without it the app looks into the video itself and finds the sound there.
    """
    try:
        text, base = get(url)
        text = text.decode("utf-8", "replace")
    except Exception:
        try:
            text, base = next((t for r in globalping(url, [{"country": "AZ", "limit": 6}]) if (t := text_of(r))), ""), url
        except Unknown:
            return None
    new = variant(text, base, best=True) if silent(text) else None
    return new if new and usable(new) else None


def pick(ch, reason, minutes):
    """First candidate that passes the test, or None."""
    cands = candidates(ch)
    if reason == "has no sound" and (same := direct(ch["url"])):
        cands.insert(0, (same, "same stream, direct link"))
    print(f'{ch["name"]} {reason}; {len(cands)} new links to test')
    res = {}
    check_all([{"name": f'{ch["name"]} <- {u}', "url": u} for u, _ in cands], 6, minutes, res)
    ok = [(u, src, res[f'{ch["name"]} <- {u}'][0][1]) for u, src in cands if res[f'{ch["name"]} <- {u}'][0][0]]
    ok = [x for x in ok if not x[2]["lacks"]]
    best = [x for x in ok if x[2]["opened"] and x[2]["freezes"] == 0]
    if reason != "freezes":
        best += [x for x in ok if x[2]["opened"] and not froze(x[2])]
        # Opens in Azerbaijan but cannot be watched from here: never from the open lists.
        best += [x for x in ok if not x[2]["opened"] and x[1] in ("BACKUP-LINKS.md", "same stream, direct link")]
    return best[0][:2] if best else None


# ---------- writing results ----------

def add_backup(name, url, reason, day):
    path = ROOT / "BACKUP-LINKS.md"
    text = path.read_text(encoding="utf-8").rstrip("\n")
    if "## Replaced links" not in text:
        text += "\n\n## Replaced links\n\nLinks the automatic check took out. They are tested again when the channel needs a new link.\n\n| Channel | Link | Reason | Date |\n|---|---|---|---|"
    path.write_text(f"{text}\n| {name} | `{url}` | {reason} | {day} |\n", encoding="utf-8")


def add_changelog(changes, hide, back, day):
    path = ROOT / "CHANGELOG.md"
    lines = [f"## {day}, automatic link repair", ""]
    lines += [f"- Hidden on the TV: {n}, the link {r} and no better one is known. The search goes on." for n, r in hide.items()]
    lines += [f"- Shown again: {n}." for n in back]
    lines += [f'- {n}: old link {reason}. New link from {src}: `{new}`.' for n, _, new, reason, src in changes]
    lines += ["- Verified: 3 checks within about an hour. A new link opened in Azerbaijan and did not freeze in the test. To be checked on the TV: that it is the right channel.",
              "- Roll back: see docs/RUNBOOK.md, \"Put an old link back\"."]
    path.write_text(path.read_text(encoding="utf-8").replace("# Changelog\n", "# Changelog\n\n" + "\n".join(lines) + "\n", 1), encoding="utf-8")


def gh(*args):
    return subprocess.run(["gh", *args], capture_output=True, text=True, check=True).stdout


def sync_issues(problems):
    """One open Issue per title in problems {title: text}; closes the solved ones and repeats."""
    repo = f'repos/{os.environ["GH_REPO"]}/issues'
    mine = [i for i in json.loads(gh("api", f"{repo}?state=open&per_page=100")) if i["user"]["login"] == "github-actions[bot]" and "pull_request" not in i]
    seen = set()
    for i in sorted(mine, key=lambda i: i["number"]):
        if i["title"] in problems and i["title"] not in seen:
            seen.add(i["title"])
            continue
        why = "Repeat of an older Issue." if i["title"] in seen else "Solved: the last check found no problem."
        gh("api", "-X", "POST", f'{repo}/{i["number"]}/comments', "-f", f"body={why}")
        gh("api", "-X", "PATCH", f'{repo}/{i["number"]}', "-f", "state=closed")
    for title, text in problems.items():
        if title not in seen:
            gh("api", "-X", "POST", repo, "-f", f"title={title}", "-f", f"body={text}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--write", action="store_true", help="change files and Issues (default: only report)")
    ap.add_argument("--gap", type=float, default=25, help="minutes between the 3 checks")
    ap.add_argument("--minutes", type=float, default=10, help="minutes to watch a suspect or a new link")
    ap.add_argument("--first", type=float, default=5, help="minutes to watch in the first check")
    ap.add_argument("--only", nargs="*", help="check only these channels")
    ap.add_argument("--override", nargs="*", default=[], metavar="NAME=URL", help="test only: pretend a channel has this link")
    a = ap.parse_args()
    if a.write and a.override:
        ap.error("--override cannot be used with --write")
    day = time.strftime("%Y-%m-%d", time.gmtime(time.time() + 4 * 3600))  # date in Baku

    data = playlist.load()
    chs = playlist.channels(data)
    path = ROOT / "status.json"
    status = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {"month": "", "channels": {}}
    known = {c["name"]: (s := status["channels"].get(c["name"], {})).get("url") == c["url"] and s.get("opens_in_az", False) for c in chs}
    for o in a.override:
        name, url = o.split("=", 1)
        c = next(c for c in chs if c["name"] == name)
        c["test_backup"], c["url"], known[name] = c["url"], url, True
    if a.only:
        chs = [c for c in chs if c["name"] in a.only]

    show_limit()
    results, start = {}, time.time()
    check_all(chs, 1, a.first, results)
    hidden = {c["name"]: c["hidden"]["reason"] for c in chs if c.get("hidden")}
    bad = [c for c in chs if c["name"] in hidden or suspect(results[c["name"]], known[c["name"]])]
    many = len(bad) - len(hidden)
    for n in (1, 2):
        if bad and many <= 2 * MAX_BAD:
            print(f"-- check {n + 1}: {len(bad)} suspects", flush=True)
            time.sleep(max(0, start + n * a.gap * 60 - time.time()))
            check_all(bad, 6, a.minutes, results)
    reasons = {c["name"]: r for c in bad if (r := verdict(results[c["name"]], known[c["name"]]))}
    back = [c["name"] for c in bad if c["name"] in hidden and c["url"] not in c.get("bad_links", []) and works(results[c["name"]])]
    reasons = {n: r for n, r in {**reasons, **{n: reasons.get(n, r) for n, r in hidden.items()}}.items() if n not in back}
    look = [c for c in bad if c["name"] in back or reasons.get(c["name"]) in ("freezes", "stands still")]
    if many <= 2 * MAX_BAD and look:
        with ThreadPoolExecutor(3) as pool:
            flows = dict(zip([c["name"] for c in look], pool.map(lambda c: az_flow(c["url"]), look)))
        for c in look:
            n, (flow, note) = c["name"], flows[c["name"]]
            print(f"{n}: from Azerbaijan over 3 minutes: {note}")
            if n in hidden:
                if n in back and flow is not True:  # back only when it is sure
                    back.remove(n)
                    reasons[n] = hidden[n]
            elif flow is False:
                reasons[n] = "stands still"
            elif flow and c["country"] == "az":  # local servers are far from GitHub: fine in Azerbaijan is fine
                del reasons[n]
    problems, changes, hide = {}, [], {}
    if many > 2 * MAX_BAD or len(reasons.keys() - hidden.keys()) > MAX_BAD:
        back = []
        problems["Automatic check stopped: too many bad channels"] = f"{max(many, len(reasons.keys() - hidden.keys()))} channels looked bad at once, so nothing was changed. The check itself or its network is probably the cause."
        print("too many bad channels, nothing changed:", reasons or [c["name"] for c in bad])
    else:
        broken = [c for c in bad if c["name"] in reasons]
        if broken:
            with ThreadPoolExecutor(len(broken)) as pool:
                picks = list(pool.map(lambda c: pick(c, reasons[c["name"]], a.minutes), broken))
            for c, new in zip(broken, picks):
                if new:
                    changes.append((c["name"], c["url"], new[0], reasons[c["name"]], new[1]))
                    if c["name"] in hidden:
                        back.append(c["name"])
                    continue
                if c["name"] not in hidden and reasons[c["name"]] in HIDE:
                    hide[c["name"]] = reasons[c["name"]]
                shown = "It is hidden on the TV until a link works." if c["name"] in hidden or c["name"] in hide else "It stays in the playlist."
                problems[f'No working link: {c["name"]}'] = f'The link {reasons[c["name"]]} and no better link was found. {shown}'

    # What is known about each channel. "opens_in_az" = opened from Azerbaijan at least once with this link.
    replaced = {n: new for n, _, new, _, _ in changes}
    old = {} if a.only else status["channels"]
    now = dict(status["channels"]) if a.only else {}
    for c in chs:
        rs, url = results[c["name"]], replaced.get(c["name"], c["url"])
        same = old.get(c["name"], {}).get("url") == url
        now[c["name"]] = {"url": url,
                          "opens_in_az": c["name"] in replaced or known[c["name"]] or any(r[0] for r in rs),
                          "opens_abroad": c["name"] in replaced or any(r[1]["opened"] for r in rs) or (same and old[c["name"]].get("opens_abroad", False)),
                          "problem": None if c["name"] in replaced else reasons.get(c["name"])}
    blind = [n for n, rs in results.items() if all(r[0] is None and not r[1]["opened"] for r in rs)]
    unknown = [n for n, s in now.items() if not s["opens_in_az"] and not s["opens_abroad"]]

    report = [f"## Check {day}", "", f"- Channels: {len(chs)}", f'- Bad: {", ".join(f"{n} ({r})" for n, r in reasons.items()) or "none"}',
              *[f"- Replaced: {n} → `{new}` ({src})" for n, _, new, _, src in changes], *[f"- {t}" for t in problems],
              f'- Hidden now: {", ".join(f"{n} ({r})" for n, r in hide.items()) or "none"}', f'- Shown again: {", ".join(back) or "none"}',
              f'- Hidden before and still without a link: {", ".join(n for n in hidden if n not in back) or "none"}',
              f'- Not tested this time: {", ".join(blind) or "none"}',
              f'- Cannot be checked, so never changed: {", ".join(unknown) or "none"}']
    print("\n".join(report))
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        open(os.environ["GITHUB_STEP_SUMMARY"], "a").write("\n".join(report) + "\n")
    if not a.write:
        return

    if changes or hide or back:
        for g in data["groups"]:
            for c in g["channels"]:
                c["url"] = replaced.get(c["name"], c["url"])
                if c["name"] in hide:
                    c["hidden"] = {"reason": hide[c["name"]], "since": day}
                elif c["name"] in back:
                    c.pop("hidden", None)
        playlist.save(data)
        for n, was, _, reason, _ in changes:
            add_backup(n, was, reason, day)
        add_changelog(changes, hide, back, day)
    # "month" changes once a month: this commit keeps the GitHub schedule alive (it stops after 60 quiet days).
    path.write_text(json.dumps({"month": day[:7], "channels": now}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    if not a.only:
        sync_issues(problems)


if __name__ == "__main__":
    main()
