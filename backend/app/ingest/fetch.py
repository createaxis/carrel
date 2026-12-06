"""Polite fetcher: robots.txt first, one request every 2 s per host, capped page count, identifying User-Agent.

Run once to build `data/snapshot/`; the demo, tests and CI never re-crawl.
"""
from __future__ import annotations

import asyncio
import json
import re
import time
import urllib.robotparser
from urllib.parse import urljoin, urlparse

import httpx

from app.ingest.clean import parse_faq_page
from app.ingest.sources import SNAPSHOT, Library

UA = "CarrelDemoBot/1.0 (+https://github.com/createaxis/carrel)"
DELAY_S = 2.0
_FAQ_LINK = re.compile(r'href="((?:https?://[^"/]+)?/(?:[\w-]+/)?faq/\d+)"')


class PoliteClient:
    def __init__(self) -> None:
        self.client = httpx.AsyncClient(headers={"User-Agent": UA}, timeout=25, follow_redirects=True)
        self.robots: dict[str, urllib.robotparser.RobotFileParser] = {}
        self.last: dict[str, float] = {}

    async def allowed(self, url: str) -> bool:
        host = urlparse(url).netloc
        if host not in self.robots:
            rp = urllib.robotparser.RobotFileParser()
            try:
                r = await self.client.get(f"https://{host}/robots.txt")
                rp.parse(r.text.splitlines() if r.status_code == 200 else [])
            except httpx.HTTPError:
                rp.parse([])
            self.robots[host] = rp
        return self.robots[host].can_fetch(UA, url)

    async def get(self, url: str) -> str | None:
        if not await self.allowed(url):
            print(f"  skip (robots.txt): {url}")
            return None
        host = urlparse(url).netloc
        wait = self.last.get(host, 0) + DELAY_S - time.monotonic()
        if wait > 0:
            await asyncio.sleep(wait)
        self.last[host] = time.monotonic()
        try:
            r = await self.client.get(url)
        except httpx.HTTPError as e:
            print(f"  error {type(e).__name__}: {url}")
            return None
        return r.text if r.status_code == 200 else None

    async def close(self) -> None:
        await self.client.aclose()


async def fetch_library(lib: Library) -> int:
    """Discover FAQ pages from the library's help home page (plus seeds) and save cleaned snapshots."""
    pc = PoliteClient()
    out_dir = SNAPSHOT / lib.id
    out_dir.mkdir(parents=True, exist_ok=True)
    try:
        home = await pc.get(lib.homepage) or ""
        urls = list(dict.fromkeys([*lib.seeds, *(urljoin(lib.homepage, m) for m in _FAQ_LINK.findall(home))]))
        urls = [u for u in urls if urlparse(u).netloc == urlparse(lib.homepage).netloc][: lib.max_pages]
        saved = 0
        for url in urls:
            html = await pc.get(url)
            if not html:
                continue
            page = parse_faq_page(html, url)
            if not page or len(page["answer"]) < 40:
                continue
            page.update(library=lib.id, fetched_at=time.strftime("%Y-%m-%d"))
            fid = re.search(r"/faq/(\d+)", url)
            (out_dir / f"{fid.group(1) if fid else saved}.json").write_text(json.dumps(page, ensure_ascii=False, indent=1), encoding="utf-8")
            saved += 1
            print(f"  saved: {page['question'][:80]}")
        return saved
    finally:
        await pc.close()
