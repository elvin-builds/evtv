"""Builds evtv.m3u from channels.json. Run: python3 tools/playlist.py"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def load():
    return json.loads((ROOT / "channels.json").read_text(encoding="utf-8"))


def channels(data):
    """All channels once, hidden ones too, each with the country of its group."""
    return [dict(c, country=g["country"]) for g in data["groups"] for c in g["channels"]]


def render(data):
    by_name = {c["name"]: c for g in data["groups"] for c in g["channels"]}
    main = data["main_group"]
    # "#fav" keeps the link unique: the app drops a second entry with the same link. It is not sent to the server.
    rows = [(main["name"], by_name[n], by_name[n]["url"] + "#fav") for n in main["channels"]]
    rows += [(g["name"], c, c["url"]) for g in data["groups"] for c in g["channels"]]
    urls = [r[2] for r in rows]
    if len(urls) != len(set(urls)):
        raise ValueError("the same link is used twice")
    out = ['#EXTM3U x-tvg-url="{0}" url-tvg="{0}"'.format(data["epg"])]
    for n, (group, c, url) in enumerate(rows, 1):
        if c.get("hidden"):  # not shown on the TV, but it keeps its number and its place for the day it works again
            continue
        logo = f' tvg-logo="{c["logo"]}"' if c["logo"] else ""
        out += [f'#EXTINF:-1 tvg-chno="{n}" tvg-id="{c["id"]}" tvg-name="{c["name"]}"{logo} group-title="{group}",{c["name"]}', url]
    return "\n".join(out) + "\n"


def save(data):
    text = render(data)
    (ROOT / "channels.json").write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    (ROOT / "evtv.m3u").write_text(text, encoding="utf-8")


if __name__ == "__main__":
    (ROOT / "evtv.m3u").write_text(render(load()), encoding="utf-8")
