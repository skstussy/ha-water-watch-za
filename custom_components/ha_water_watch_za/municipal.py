"""Read-only municipal bulletin adapters. Match names on the Home Assistant host."""

import asyncio
import re
from datetime import datetime, timedelta
from hashlib import sha256
from html import unescape
from urllib.parse import urlsplit

from .analytics import SAST
from .model import instant, text

CITIES = {
    "CPT": "Cape Town",
    "TSH": "Tshwane",
    "ETH": "eThekwini",
    "JHB": "Johannesburg",
    "NMB": "Nelson Mandela Bay",
    "EKU": "Ekurhuleni",
}
SITES = {
    "CPT": "https://github.com/cityofcapetown/service-alerts-connector",
    "TSH": "https://www.tshwane.gov.za/?cat=60",
    "ETH": "https://www.durban.gov.za/pages/government/media",
    "JHB": "https://www.johannesburgwater.co.za/daily-water-notices/",
    "NMB": "https://www.nelsonmandelabay.gov.za/alerts",
    "EKU": "https://www.ekurhuleni.gov.za/category/press-releases/service-delivery-interruptions/",
}
ENDPOINTS = {
    "TSH": "https://www.tshwane.gov.za/?rest_route=/wp/v2/posts&categories=60&search=water&per_page=50&_fields=id,date,link,title,content",
    "JHB": "https://www.johannesburgwater.co.za/wp-json/wp/v2/posts?search=water&per_page=20&_fields=id,date,link,title,content",
    "ETH": SITES["ETH"],
    "NMB": SITES["NMB"],
}
WATER = re.compile(r"\b(?:water(?:main|works)?|reservoirs?|aqueduct)\b", re.I)
RELEVANT = re.compile(
    r"postpon|cancel|withdraw|reschedul|interruption|disrupt|shut.?down|supply|restor|maintenance|restric|pressure|burst|relocation|outage|closure|inflow|shortage|repair|reservoir",
    re.I,
)
DATE = r"\b(\d{1,2})\s+(January|February|March|April|May|June|July|August|September|October|November|December)\s+(20\d\d)\b"
CLOCK = r"([01]?\d|2[0-3])[:h]([0-5]\d)"
MONTHS = (
    "january february march april may june july august september october november december".split()
)


def clean(s):
    return " ".join(unescape(re.sub(r"<[^>]*>", " ", s)).split())


def schedule(body, published):
    """Use only unambiguous same-day times in the text. Never guess overnight dates."""
    dates = set(re.findall(DATE, body.lower(), re.I))
    clocks = re.findall(r"\b" + CLOCK + r"\s*(?:until|to|[-–])\s*" + CLOCK + r"\b", body, re.I)
    if len(dates) != 1 or len(clocks) != 1 or re.search(CLOCK + r"\s*(?:am|pm)\b", body, re.I):
        return None, None
    d, m, y = dates.pop()
    a, b, c, f = map(int, clocks[0])
    try:
        start = datetime(int(y), MONTHS.index(m) + 1, int(d), a, b, tzinfo=SAST)
    except ValueError:
        return None, None
    end = start.replace(hour=c, minute=f)
    if not (
        start < end and published.date() <= start.date() <= published.date() + timedelta(days=60)
    ):
        return None, None
    return start.isoformat(), end.isoformat()


def wordpress(code, data):
    if not isinstance(data, list) or not data:
        raise ValueError("Municipal posts unavailable")
    for post in data:
        url = post["link"]
        if urlsplit(url).netloc != urlsplit(SITES[code]).netloc or urlsplit(url).scheme != "https":
            continue
        yield (
            str(post["id"]),
            datetime.fromisoformat(post["date"]).replace(tzinfo=SAST),
            clean(post["title"]["rendered"]),
            clean(post["content"]["rendered"]),
            url,
        )


def bay(data):
    parts = data.split("<b>Published:</b>", 81)
    if len(parts) == 1:
        raise ValueError("Municipal format changed")
    for part in parts[1:81]:
        stamp = part.split("<", 1)[0].strip()
        if not re.fullmatch(r"\d{1,2} [A-Za-z]{3} \d{4}", stamp):
            continue
        body = part.partition("<p>")[2].partition("</p>")[0]
        title = clean(re.split(r"<br\b", body, maxsplit=1, flags=re.I)[0])
        if not title:
            continue
        yield (
            stamp + title,
            datetime.strptime(stamp, "%d %b %Y").replace(tzinfo=SAST),
            title,
            clean(body),
            SITES["NMB"],
        )


def durban_links(page):
    links = re.findall(
        r'href="(https://www\.durban\.gov\.za/press-statement/[\w%+-]+)"[^>]*>([^<]+)</a>', page
    )
    if not links:
        raise ValueError("Municipal index unavailable")
    result = {}
    for url, title in links[:140]:
        if WATER.search(title) and RELEVANT.search(title):
            result[url] = clean(title)
            if len(result) == 4:
                break
    return result


def durban_article(url, title, page):
    stamp = re.search(r"Date:\s*(\d{1,2}/\d{1,2}/\d{4})\b", page)
    body = clean(page.partition('class="article-content">')[2].partition("</div>")[0])
    if not stamp or not body:
        raise ValueError("Missing dated municipal article")
    return url, datetime.strptime(stamp[1], "%m/%d/%Y").replace(tzinfo=SAST), title, body, url


def parse_posts(code, posts, places, now):
    local = now.astimezone(SAST)
    newest = None
    items = {}
    for ref, issued, title, body, url in posts:
        if issued > local + timedelta(hours=1) or not title or not body:
            continue
        if (
            not WATER.search(title)
            or not RELEVANT.search(title)
            or re.search(r"\b(?:power|electricity) (?:supply|shutdown|outage)", title, re.I)
        ):
            continue
        newest = max(newest or issued, issued)
        cancelled = bool(re.search(r"postpon|cancel|withdraw|reschedul", title + " " + body, re.I))
        planned = bool(re.search(r"\bplanned\b|\bscheduled\b", title, re.I)) and not cancelled
        start, end = schedule(body, issued) if planned else (None, None)
        if end and instant(end) <= now:
            continue
        if not end and local - issued > timedelta(days=7):
            continue
        for place in places:
            if place["city"] != code:
                continue
            matches = [
                term
                for term in place["areas"]
                if re.search(r"(?<!\w)" + re.escape(term) + r"(?!\w)", title + " " + body, re.I)
            ]
            if not matches:
                continue
            key = sha256((code + ref).encode()).hexdigest()[:16]
            items[place["key"], key] = dict(
                id=key,
                place=place["key"],
                area=", ".join(matches),
                title=text(title, 190),
                detail=text(body, 360),
                url=url,
                published=issued.isoformat(),
                planned=bool(start),
                start=start,
                end=end,
                closed=False,
                status="Schedule change" if cancelled else "Scheduled" if start else "Bulletin",
            )
    if not newest:
        raise ValueError("No dated water bulletins")
    # A later change for the same place and area makes an older schedule uncertain.
    for row in items.values():
        if row["planned"] and any(
            other["place"] == row["place"]
            and other["status"] == "Schedule change"
            and other["published"] >= row["published"]
            and other["area"] == row["area"]
            for other in items.values()
        ):
            row.update(planned=False, start=None, end=None, status="Check revised schedule")
    return dict(latest=newest.isoformat(), rows=list(items.values()))


async def bulletins(client, code, places, now):
    payload = await client.get(ENDPOINTS[code], code in ("NMB", "ETH"))
    if code == "ETH":
        posts = []
        for url, title in (await asyncio.to_thread(durban_links, payload)).items():
            posts.append(durban_article(url, title, await client.get(url, True)))
    elif code == "NMB":
        posts = bay(payload)
    else:
        posts = wordpress(code, payload)
    return await asyncio.to_thread(parse_posts, code, posts, places, now)


def places_view(rt, now):
    """Keep secondary properties out of household pressure and reserve estimates."""
    output = []
    for p in rt.options.get("places", []):
        code = p["city"]
        key = p["key"]
        latest = None
        if code == "CPT":
            rows = []
            sources = ("planned", "unplanned")
            state = "Connected" if all(rt.get(src) is not None for src in sources) else "Incomplete"
            for src in sources:
                for row in rt.get(src) or []:
                    if key in row.get("places", []):
                        rows.append(
                            {
                                k: row[k]
                                for k in (
                                    "id",
                                    "area",
                                    "title",
                                    "detail",
                                    "start",
                                    "end",
                                    "planned",
                                    "closed",
                                    "status",
                                )
                            }
                        )
        else:
            data = rt.get(code)
            state = "Official link" if code not in ENDPOINTS else "Unavailable"
            rows = []
            if data:
                latest = data["latest"]
                state = (
                    "Recent bulletins"
                    if now - instant(latest) <= timedelta(days=7)
                    else "Older bulletins"
                )
                rows = [
                    r
                    for r in data["rows"]
                    if r["place"] == key
                    and (
                        instant(r["end"]) > now
                        if r["end"]
                        else now - instant(r["published"]) <= timedelta(days=7)
                    )
                ]
        output.append(
            dict(
                key=key,
                name=p["name"],
                city=CITIES[code],
                code=code,
                areas=p["areas"],
                radius=p.get("radius", 0),
                point=p.get("point") if p.get("marker") else None,
                state=state,
                latest=latest,
                link=SITES[code],
                rows=rows,
            )
        )
    return output


def place_changes(rt, source, now):
    """Baseline each provider separately and notify only fresh, matching revisions."""
    if rt.get(source) is None:
        return []
    events = []
    fresh = {}
    previous = rt.place_samples.get(source)
    for place in places_view(rt, now):
        if place["code"] == "CPT":
            if source not in ("unplanned", "planned"):
                continue
        elif source != place["code"]:
            continue
        for row in place["rows"]:
            if place["code"] == "CPT" and row["planned"] != (source == "planned"):
                continue
            key = place["key"], row["id"]
            state = (row["status"], row["start"], row["end"], row["title"], row["detail"])
            fresh[key] = state
            if (
                previous is None
                or previous.get(key) == state
                or (row["closed"] and key not in previous)
            ):
                continue
            if row.get("published") and now - instant(row["published"]) > timedelta(days=7):
                continue
            events.append(("place", dict(row, place=place["key"], name=place["name"], local=False)))
    rt.place_samples[source] = fresh
    return events
