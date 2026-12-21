"""Read-only, keyless providers. No address or HA coordinates leave the host."""

import asyncio
import json
import math
from collections import deque
from datetime import UTC, datetime, timedelta
from email.utils import parsedate_to_datetime
from urllib.parse import urlsplit

from aiohttp import ClientError, ClientTimeout

from .const import CITY, DAMS, DWS
from .model import alerts, check_age, history, provincial, storage, text
from .municipal import ENDPOINTS, bulletins
from .water import RAIN_URL, rainfall


class Down(Exception):
    def __init__(self, message, retry=None):
        super().__init__(message)
        self.retry = retry


def delay(value):
    try:
        return max(
            900,
            int(value)
            if value.isdigit()
            else math.ceil((parsedate_to_datetime(value) - datetime.now(UTC)).total_seconds()),
        )
    except (ValueError, OverflowError, TypeError):
        return 900


class Client:
    def __init__(self, session):
        self.session = session
        self.cache = {}
        self.locks = {}
        self.blocked = {}
        self.calls = {}
        self.next_attempt = {}

    def usage(self):
        cutoff = datetime.now(UTC) - timedelta(days=1)
        for calls in self.calls.values():
            while calls and calls[0] < cutoff:
                calls.popleft()
        return {name: len(calls) for name, calls in self.calls.items() if calls}

    async def get(self, url, html=False):
        host = urlsplit(url).netloc
        async with self.locks.setdefault(host, asyncio.Lock()):
            now = datetime.now(UTC)
            if until := self.blocked.get(host):
                if until > now:
                    raise Down("Provider paused", math.ceil((until - now).total_seconds()))
            old = self.cache.get(url)
            if until := self.next_attempt.get(url):
                if until > now:
                    raise Down("Waiting to retry", math.ceil((until - now).total_seconds()))
            minimum = {CITY + "unplanned": 210, CITY + "planned": 3600, RAIN_URL: 21600}.get(
                url, 300
            )
            if (
                url == RAIN_URL
                and old
                and (old[0] + timedelta(hours=2)).date() != (now + timedelta(hours=2)).date()
            ):
                old = None
            if old and now - old[0] < timedelta(seconds=minimum):
                return old[1]
            headers = {
                "User-Agent": "Water-Watch-ZA/0.7.0 (+https://github.com/skstussy/ha-water-watch-za)"
            }
            if old and old[2]:
                headers["If-None-Match"] = old[2]
            try:
                self.usage()
                self.calls.setdefault(host, deque()).append(now)
                self.next_attempt = {k: t for k, t in self.next_attempt.items() if t > now}
                self.next_attempt[url] = now + timedelta(seconds=minimum)
                async with self.session.get(
                    url, headers=headers, timeout=ClientTimeout(total=22), allow_redirects=False
                ) as res:
                    if res.status == 304 and old:
                        self.next_attempt.pop(url, None)
                        self.cache[url] = (now, *old[1:])
                        return old[1]
                    if res.status in (429, 503):
                        sec = min(31536000, delay(res.headers.get("Retry-After", "")))
                        self.blocked[host] = datetime.now(UTC) + timedelta(
                            seconds=min(sec, 31536000)
                        )
                        raise Down("Provider paused", sec)
                    if res.status != 200:
                        raise Down(f"HTTP {res.status}")
                    buf = bytearray()
                    async for chunk in res.content.iter_chunked(65536):
                        buf.extend(chunk)
                        if len(buf) > 12_000_000:
                            raise Down("Response too large")
                    data = buf.decode("utf-8", errors="replace") if html else json.loads(buf)
                    if len(self.cache) >= 24 and url not in self.cache:
                        self.cache.pop(next(iter(self.cache)))
                    self.next_attempt.pop(url, None)
                    self.cache[url] = (now, data, res.headers.get("ETag"))
                    return data
            except (ClientError, TimeoutError, ValueError):
                raise Down("Network or response error") from None

    async def read(self, source, options, point):
        now = datetime.now(UTC)
        if source in ENDPOINTS:
            return await bulletins(self, source, options.get("places", []), now)
        if source == "rain":
            return rainfall(await self.get(RAIN_URL), now)
        if source in ("planned", "unplanned"):
            rows = await self.get(CITY + source)
            return alerts(rows, source == "planned", options, point)
        if source == "province":
            region = options["region"]
            html = await self.get(DWS + ("WC" if region == "CPT" else region), True)
            return check_age(provincial(html), 16, now)
        if source == "history":
            start = (now.date() - timedelta(days=5 * 366)).isoformat()
            return history(await self.get(DAMS + "history?from=" + start))
        summary = check_age(await self.get(DAMS + "summary"), 7, now)
        if source == "restriction":
            level = text(summary["restriction"]["level"])
            if not level:
                raise ValueError("Missing restriction level")
            return {
                "level": level,
                "date": summary["date"],
                "effective": text(summary["restriction"].get("effectiveFrom")),
            }
        return storage(summary, await self.get(DAMS + "dams"))
