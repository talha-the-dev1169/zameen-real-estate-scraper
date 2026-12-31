"""Read public or locally supplied property pages without following redirects."""
import re
import time
from urllib.parse import urlsplit, unquote, quote

import requests
from bs4 import BeautifulSoup


def link(value, key):
    try:
        parts = urlsplit(str(value or "").strip())
        if parts.scheme or parts.netloc:
            if (parts.scheme, parts.netloc) != ("https", "www.zameen.com"):
                return ""
            if not parts.path.startswith("/Property/"):
                return ""
        name = unquote(parts.path.lstrip("/").removeprefix("Property/").removesuffix(".html"))
        if re.search(r"[/\\%?#\x00-\x1f]", name):
            return ""
        if not re.fullmatch(r".+-" + re.escape(key) + r"-[0-9]+-[0-9]+", name):
            return ""
        return "https://www.zameen.com/Property/" + quote(name, safe="!$&'()*+,;=:@") + ".html"
    except (ValueError, UnicodeError):
        return ""


def parse_page(content, key):
    page = BeautifulSoup(content, "html.parser")
    if page.title and "security check" in page.title.get_text().lower():
        return "blocked", "", ""
    canonical = page.select_one('link[rel~="canonical"][href]')
    url = link(canonical["href"], key) if canonical else ""
    if canonical and not url:
        return "ID mismatch", "", ""
    text = page.get_text(" ", strip=True)
    identity = re.search(r"Property\s*ID\s*[:#]?\s*(\d+)", text, re.I)
    if (identity and identity[1] != key) or (not identity and not url):
        return "ID unconfirmed", "", ""
    for tag in page.select("script,style,button,noscript"):
        tag.decompose()
    node = page.select_one('[aria-label="Property description" i], [itemprop="description"]:not(meta)')
    if node:
        desc = node.get_text(" ", strip=True)
    else:
        heading = next((h for h in page.select("h1,h2,h3,h4")
                        if h.get_text(strip=True).lower() == "description"), None)
        chunks = []
        if heading:
            for item in heading.next_elements:
                if item.name in ("h1", "h2", "h3", "h4", "footer", "nav"):
                    break
                if item.name is None and item.parent != heading and item.strip():
                    chunks.append(item.strip())
        desc = " ".join(chunks)
    desc = re.sub(r"^Description\s+", "", desc, flags=re.I).strip()
    if not desc or desc.lower() == "description" or desc.endswith(("...", "…")):
        return "description unavailable", "", url
    return "matched", desc, url


def enrich(df, clean, folder=None):
    with requests.Session() as session:
        for i, row in df.iterrows():
            key, url = row["Property ID"], row["Property URL"]
            if i % 25 == 0:
                print(f"Detail {i+1} / {len(df)}")
            try:
                if folder:
                    path = folder / (key + ".html")
                    if not path.is_file():
                        continue
                    content = path.read_bytes()
                elif url:
                    if i:
                        time.sleep(2)
                    response = session.get(url, timeout=(10, 30), allow_redirects=False)
                    if response.status_code != 200:
                        df.at[i, "Detail Status"] = f"HTTP {response.status_code}"
                        if response.status_code in (401,403,429) or response.status_code >= 500:
                            print("Detail requests stopped. HTTP", response.status_code)
                            break
                        continue
                    content = response.content
                else:
                    continue
                status, desc, canonical = parse_page(content, key)
                df.at[i, "Detail Status"] = status
                if status == "blocked":
                    print("Security check. Stopping detail requests.")
                    break
                if canonical:
                    df.at[i, "Property URL"] = canonical
                    df.at[i, "URL Source"] = "canonical"
                if desc:
                    value = clean(desc)
                    prefix = row["Description"].rstrip(".… ").casefold()
                    if prefix and not value.casefold().startswith(prefix):
                        df.at[i, "Detail Status"] = "excerpt differs"
                        continue
                    df.at[i, "Description"] = value
                    df.at[i, "Description Source"] = "local page" if folder else "property page"
            except (requests.RequestException, OSError) as exc:
                df.at[i, "Detail Status"] = type(exc).__name__
                if not folder:
                    print("Detail requests stopped.", exc)
                    break
            except Exception as exc:
                df.at[i, "Detail Status"] = type(exc).__name__
