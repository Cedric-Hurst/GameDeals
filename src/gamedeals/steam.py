from __future__ import annotations

import re
from typing import Dict, List

import requests


STEAM_SALE_HUB = "https://store.steampowered.com/sale/"
STEAM_SPECIALS = "https://store.steampowered.com/specials?l=en"


def get_current_sales() -> List[Dict[str, str]]:
    sales: List[Dict[str, str]] = []
    seen = set()

    # Primary: sale hub index
    try:
        r = requests.get(STEAM_SALE_HUB, timeout=25)
        r.raise_for_status()
        html = r.text
        soup = None
        try:
            from bs4 import BeautifulSoup  # type: ignore

            soup = BeautifulSoup(html, "html.parser")
        except Exception:
            soup = None

        if soup is not None:
            anchors = soup.select('a[href^="/sale/"]')
            for a in anchors:
                href = a.get("href") or ""
                if not href:
                    continue
                url = href if href.startswith("http") else f"https://store.steampowered.com{href}"
                m = re.search(r"https://store\.steampowered\.com/sale/([a-z0-9\-]+)", url, re.I)
                if not m:
                    continue
                slug = m.group(1)
                if slug in {"about"}:
                    continue
                if slug in seen:
                    continue
                seen.add(slug)
                title = a.get("aria-label") or a.get_text(strip=True)
                if not title:
                    tnode = a.find(class_=re.compile(r"title|heading|name", re.I))
                    if tnode:
                        title = tnode.get_text(strip=True)
                sales.append({"title": title or slug.replace("-", " ").title(), "url": url})
        else:
            # Regex fallback: scan for /sale/<slug> anchors
            for m in re.finditer(r'<a[^>]+href=\"(/sale/[a-z0-9\-]+)\"[^>]*>(.*?)</a>', html, re.I):
                href = m.group(1)
                url = f"https://store.steampowered.com{href}"
                slug_m = re.search(r"/sale/([a-z0-9\-]+)", href, re.I)
                slug = slug_m.group(1) if slug_m else href
                if slug in seen:
                    continue
                seen.add(slug)
                inner = m.group(2)
                text = re.sub(r"<[^>]+>", " ", inner)
                text = re.sub(r"\s+", " ", text).strip()
                sales.append({"title": text or slug.replace("-", " ").title(), "url": url})
    except Exception:
        pass

    # Fallback: include top specials page as a generic sale indicator
    if not sales:
        try:
            r = requests.get(STEAM_SPECIALS, timeout=20)
            r.raise_for_status()
            soup = BeautifulSoup(r.text, "html.parser")
            # Try to grab headline text
            h1 = soup.find(["h1", "h2"])
            title = (h1.get_text(strip=True) if h1 else "Steam Specials")
            sales.append({"title": title, "url": STEAM_SPECIALS})
        except Exception:
            pass

    # De-dupe by URL
    deduped: List[Dict[str, str]] = []
    seen_urls = set()
    for s in sales:
        u = s.get("url")
        if u and u not in seen_urls:
            seen_urls.add(u)
            deduped.append(s)
    return deduped
