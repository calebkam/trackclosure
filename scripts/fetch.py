"""Fetch Translink's GTFS-realtime alerts and save rail track closures.

Standard library only. Source data: Translink, CC BY 4.0.
"""
import json
import re
import sys
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

FEED = "https://gtfsrt.api.translink.com.au/api/realtime/SEQ/Alerts"
ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "closures.json"
BNE = timezone(timedelta(hours=10))  # Queensland has no daylight saving

LINES = {
    "ips": r"Ipswich|Rosewood", "spr": r"Springfield", "cab": r"Caboolture",
    "nam": r"Sunshine Coast|Nambour|Gympie", "kip": r"Kippa[- ]Ring|Redcliffe",
    "air": r"Airport", "doo": r"Doomben", "sho": r"Shorncliffe",
    "cle": r"Cleveland", "bee": r"Beenleigh", "gc": r"Gold Coast|Varsity Lakes",
    "fer": r"Ferny Grove",
}


def varint(buf, i):
    value = shift = 0
    while True:
        byte = buf[i]
        i += 1
        value |= (byte & 0x7F) << shift
        if byte < 0x80:
            return value, i
        shift += 7


def fields(buf):
    """Decode one protobuf message into {field_number: [values]}."""
    out, i = {}, 0
    while i < len(buf):
        key, i = varint(buf, i)
        number, kind = key >> 3, key & 7
        if kind == 0:
            value, i = varint(buf, i)
        elif kind in (1, 2, 5):
            if kind == 2:
                size, i = varint(buf, i)
            else:
                size = 8 if kind == 1 else 4
            if i + size > len(buf):
                raise ValueError("truncated feed")
            value, i = buf[i:i + size], i + size
        else:
            raise ValueError(f"unsupported wire type {kind}")
        out.setdefault(number, []).append(value)
    return out


def text(message, number):
    """Read a GTFS TranslatedString, preferring the first translation."""
    for raw in message.get(number, []):
        for translation in fields(raw).get(1, []):
            return fields(translation).get(1, [b""])[0].decode("utf-8", "replace")
    return ""


def plain(html):
    html = re.sub(r"<(br|/p|/li|/h\d|/div)[^>]*>", "\n", html, flags=re.I)
    html = re.sub(r"<[^>]+>", "", html).replace("&nbsp;", " ").replace("&amp;", "&")
    return re.sub(r"\n\s*\n+", "\n", html).strip()


def days(periods):
    found = set()
    for raw in periods:
        period = fields(raw)
        start = period.get(1, [0])[0]
        end = period.get(2, [0])[0]
        if not start:
            continue
        first = datetime.fromtimestamp(start, BNE).date()
        last = datetime.fromtimestamp(end - 1, BNE).date() if end > start else first
        for n in range(min((last - first).days, 120) + 1):
            found.add((first + timedelta(n)).isoformat())
    return sorted(found)


def lines_for(title, body):
    listed = re.search(r"Affected lines?\s*:?\s*([^\n]+)", body, re.I)
    where = re.split(r"Next normal|Dates?:|Start:|End:", listed.group(1))[0] if listed else title
    if re.search(r"\ball lines", where, re.I):
        return list(LINES)
    found = [k for k, p in LINES.items() if re.search(p, where, re.I)]
    if not found:
        found = [k for k, p in LINES.items() if re.search(p, f"{title}\n{body}", re.I)]
    return found


def sections(body):
    """Pick out 'between X and Y stations' phrases."""
    pattern = r"\bbetween ([A-Z][^.\n;]*? and [A-Z][^.\n;]*?)(?= stations?\b|[.\n;]|$)"
    return list(dict.fromkeys(re.findall(pattern, body)))


def parse(data):
    feed = fields(data)
    entities = feed.get(2, [])
    if 1 not in feed or not entities:
        raise ValueError("feed has no header or no alerts; keeping old data")
    events = {}
    for raw in entities:
        for alert_raw in fields(raw).get(5, []):
            alert = fields(alert_raw)
            title = plain(text(alert, 10))
            body = plain(text(alert, 11))
            both = f"{title}\n{body}"
            if not (re.search(r"track (closure|work)", title, re.I)
                    or re.search(r"buses (will )?replace (\w+ )?trains", body, re.I)):
                continue
            dates = days(alert.get(1, []))
            if not dates:
                continue
            url = text(alert, 8)
            event = {
                "title": title,
                "dates": dates,
                "lines": lines_for(title, body),
                "sections": sections(body),
                "details": body[:1500],
                "url": url if url.startswith("https://") else "",
            }
            events[(title, tuple(dates))] = event
    return sorted(events.values(), key=lambda e: (e["dates"][0], e["title"]))


def merge(old, new, today):
    """Keep finished closures as history; the feed drops them once over."""
    keys = {(e["title"], tuple(e["dates"])) for e in new}
    past = [e for e in old if e["dates"][-1] < today
            and (e["title"], tuple(e["dates"])) not in keys]
    return sorted(past + new, key=lambda e: (e["dates"][0], e["title"]))


def main():
    request = urllib.request.Request(FEED, headers={"User-Agent": "seq-closure-calendar"})
    with urllib.request.urlopen(request, timeout=60) as response:
        new = parse(response.read())
    old = json.loads(OUT.read_text()) if OUT.exists() else []
    events = merge(old, new, datetime.now(BNE).date().isoformat())
    OUT.write_text(json.dumps(events, indent=1) + "\n")
    print(f"{len(new)} closures in the feed, {len(events)} saved")
    if not new:
        print("::warning::No closures matched. Check the filter against the feed.")


if __name__ == "__main__":
    sys.exit(main())
