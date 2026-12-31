"""Islamabad rental search. Each NDJSON subquery is one 25-hit page."""
import argparse
import json
import time
from pathlib import Path

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

URL = "https://search.zameen.com/_msearch"
INDEX = "zameen-production-ads-en"
FIELDS = ("link title externalID location.name location.slug category.name category.slug "
          "category.nameSingular slug createdAt purpose area description shortDescription "
          "rentFrequency price rooms baths agency.name").split()


def query(offset, cursor=None):
    filters = [{"term": {key: value}} for key, value in [
        ("location.slug", "/Islamabad-3"), ("purpose", "for-rent"), ("category.slug", "Homes")]]
    body = {"size": 25, "from": offset, "track_total_hits": True,
            "query": {"bool": {"filter": filters}},
            "sort": [{"createdAt": "desc"}, {"externalID": "asc"}], "_source": FIELDS}
    if cursor:
        stamp, key = cursor
        filters.append({"bool": {"minimum_should_match": 1, "should": [
            {"range": {"createdAt": {"lt": stamp}}},
            {"bool": {"filter": [{"term": {"createdAt": stamp}},
                                 {"range": {"externalID": {"gt": key}}}]}}
        ]}})
    return json.dumps({"index": INDEX}) + "\n" + json.dumps(body) + "\n"


def fetch(session, payload):
    response = session.post(URL, data=payload, timeout=(10, 60), allow_redirects=False,
                            headers={"Content-Type": "application/x-ndjson"})
    response.raise_for_status()
    items = response.json()["responses"]
    if not isinstance(items, list) or len(items) != payload.count("\n") // 2:
        raise ValueError("Unexpected response count")
    for item in items:
        if item.get("error") or item.get("timed_out") or item.get("_shards", {}).get("failed"):
            raise ValueError(str(item)[:300])
        hits = item["hits"]["hits"]
        if not isinstance(hits, list) or len(hits) > 25:
            raise ValueError("Invalid hit list")
        yield item["hits"]


def collect(session, limit, pages, batch=10):
    total = None
    seen = set()
    cursor = None
    while True:
        page = len(pages)

        count = min(batch if page else 1, (limit or 10**9) - page)
        # Reset offsets after each batch using the last composite sort key.
        if pages:
            cursor = pages[-1]["hits"][-1]["sort"]
            if not isinstance(cursor, list) or len(cursor) != 2:
                raise ValueError("Missing pagination cursor")
        payload = "".join(query(i * 25, cursor) for i in range(count))
        if page:
            time.sleep(1)
        for result in fetch(session, payload):
            hits = result["hits"]
            info = result.get("total")
            if not pages:
                total = info.get("value") if isinstance(info, dict) and info.get("relation") == "eq" else info if isinstance(info, int) else None
                print("API total", total)
            if not hits:
                return
            signature = tuple(str(h.get("_id", h.get("sort"))) for h in hits if isinstance(h, dict))
            if signature and signature in seen:
                raise ValueError("Repeated page")
            seen.add(signature)
            pages.append(result)
            print(f"Page {len(pages)} | received {(len(pages)-1)*25+len(hits)} / {total}")
            if len(hits) < 25 or len(pages) == limit:
                return


def run(limit, batch=10):
    pages = []
    error = None
    with requests.Session() as session:
        retry = Retry(total=3, backoff_factor=1, allowed_methods={"POST"},
                      status_forcelist=[429, 500, 502, 503, 504], raise_on_status=False)
        session.mount("https://", HTTPAdapter(max_retries=retry))
        try:
            collect(session, limit, pages, batch)
        except (Exception, KeyboardInterrupt) as exc:
            error = f"{type(exc).__name__} {exc}"
            print("Stopped:", error)
    return pages, error


import html
import math
import re
from datetime import datetime, timedelta, timezone
from details import link, enrich
from tempfile import TemporaryDirectory

import pandas as pd
from openpyxl.styles import PatternFill, Font

PKT = timezone(timedelta(hours=5))


def clean(value):
    if not isinstance(value, str):
        return ""
    value = html.unescape(re.sub(r"<[^>]+>", " ", value))
    value = " ".join(re.sub(r"[\x00-\x1f\x7f\ufffe\uffff]", " ", value).split())
    return "'" + value if value.startswith(("=", "+", "-", "@")) else value


def number(value):
    try:
        n = float(str(value).replace(",", ""))
        return n if math.isfinite(n) and n >= 0 else None
    except ValueError:
        return None


def row(p):
    key = str(p["externalID"]).strip()
    title = clean(p.get("title"))
    price = number(p.get("price"))
    loc = p["location"]
    cat = p["category"]
    if not (re.fullmatch("[0-9]+", key) and int(key) and title and price and
            p["purpose"] == "for-rent" and cat[0]["slug"] == "Homes"):
        raise ValueError("invalid identity, price or scope")
    start = next(i for i, place in enumerate(loc) if place["slug"] == "/Islamabad-3")
    names = [clean(place.get("name")) for place in loc[start:]]
    area = number(p.get("area"))
    stamp = number(p.get("createdAt"))
    date = ""
    if stamp:
        try:
            date = datetime.fromtimestamp(stamp / 1000 if stamp > 1e11 else stamp, PKT).isoformat()
        except (ValueError, OSError, OverflowError):
            pass
    full = clean(p.get("description"))
    desc = full or clean(p.get("shortDescription"))
    direct = link(p.get("link"), key)
    url = direct or link(p.get("slug"), key)
    agency = p.get("agency")
    return {"Property ID": key, "Property Title": title, "Rental Price (PKR)": price,
            "Purpose": "For Rent", "Location": ", ".join(filter(None, reversed(names))),
            "Bedrooms": number(p.get("rooms")), "Bathrooms": number(p.get("baths")),
            "Property Area (sq ft)": round(area / 0.09290304, 2) if area else None,
            "Property Type": clean(cat[-1].get("nameSingular") or cat[-1].get("name")),
            "Description": desc, "Agency Name": clean(agency.get("name")) if isinstance(agency, dict) else "",
            "Posted Date": date, "Property URL": url,
            "URL Source": "API" if direct else "slug" if url else "missing",
            "Detail Status": "unchecked",
            "Description Source": "description" if full else "shortDescription" if desc else "",
            "Rent Frequency": clean(p.get("rentFrequency")),
            "Area Review": "Over 100,000 sq ft" if area and area > 9290.304 else ""}


def process(pages):
    rows = {}
    bad = duplicates = 0
    for page in pages:
        for hit in page["hits"]:
            try:
                record = row(hit["_source"])
            except Exception as exc:
                bad += 1
                if bad <= 5:
                    print("Rejected record:", type(exc).__name__, str(exc))
                continue
            key = record["Property ID"]
            if key in rows:
                duplicates += 1
            else:
                rows[key] = record
    print(f"Valid unique rows {len(rows)} | duplicates {duplicates} | rejected {bad}")
    return pd.DataFrame(rows.values()), bad, duplicates


def export(df, directory, partial=False):
    directory.mkdir(parents=True, exist_ok=True)
    stem = "islamabad_rentals" + ("_partial" if partial else "")
    with TemporaryDirectory(dir=directory) as tmp:
        csv = Path(tmp) / (stem + ".csv")
        excel = csv.with_suffix(".xlsx")
        df.to_csv(csv, index=False, encoding="utf-8-sig")
        with pd.ExcelWriter(excel, engine="openpyxl") as writer:
            df.to_excel(writer, index=False, sheet_name="Rentals")
            ws = writer.sheets["Rentals"]
            ws.freeze_panes = "C2"
            ws.auto_filter.ref = ws.dimensions
            for cell, width in zip(ws[1], [16,46,22,15,40,14,15,24,21,60,32,31,60,16,26,24,20,24]):
                cell.fill = PatternFill("solid", fgColor="13465B")
                cell.font = Font(bold=True, color="FFFFFF")
                ws.column_dimensions[cell.column_letter].width = width
            for cell in ws["C"][1:]:
                cell.number_format = '"PKR" #,##0.00'
            for cell in ws["M"][1:]:
                if cell.value:
                    cell.hyperlink = cell.value
                    cell.style = "Hyperlink"
        for path in (csv, excel):
            print("Saving", path.name)
            path.replace(directory / path.name)


def finish(pages, error, limit, directory, details=False, folder=None):
    df, bad, duplicates = process(pages)
    if df.empty:
        print("No valid results. No files written.")
        return 1
    if details or folder:
        try:
            enrich(df, clean, folder)
        except KeyboardInterrupt:
            print("Detail pass interrupted. Saving available results.")
    for field in ("URL Source", "Description Source", "Detail Status"):
        print(field, df[field].value_counts().to_dict())
    info = pages[0].get("total")
    total = info.get("value") if isinstance(info, dict) and info.get("relation") == "eq" else info if isinstance(info, int) else None
    expected = min(total, limit*25) if total is not None and limit else total
    partial = bool(error or bad or duplicates or (expected is not None and expected != len(df)))
    if partial:
        print("Incomplete or changing results. Initial target:", expected)
    export(df, directory, partial)
    return 2 if partial else 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pages", help="Positive page count or all")
    parser.add_argument("--output", type=Path, default=Path("."))
    parser.add_argument("--batch", type=int, choices=range(1,21), default=10)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--details", action="store_true", help="Check accessible property pages")
    mode.add_argument("--html-dir", type=Path, help="Local HTML files named by property ID")
    args = parser.parse_args()
    if args.html_dir and not args.html_dir.is_dir():
        parser.error("HTML directory not found")
    try:
        value = (args.pages or input("Pages (positive number or all): ")).strip().lower()
        if value != "all" and not re.fullmatch("[1-9][0-9]{0,7}", value):
            parser.error("Enter all or a positive page count")
        limit = None if value == "all" else int(value)
        return finish(*run(limit, args.batch), limit, args.output, args.details, args.html_dir)
    except Exception as exc:
        print("Run failed:", type(exc).__name__, exc)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
