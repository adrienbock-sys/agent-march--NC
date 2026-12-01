"""Collecte des sources publiques NC définies dans sources.yaml."""
import argparse, csv, datetime as dt, hashlib, json, re, sys, time
from pathlib import Path
from urllib.parse import urljoin, urlparse

import feedparser, requests, yaml
from bs4 import BeautifulSoup

UA = {"User-Agent": "agent-marche-nc/1.0 (+https://github.com/adrienbock-sys/agent-march--NC)"}
ROOT = Path(__file__).resolve().parent.parent


def get(url, **kw):
    r = requests.get(url, headers=UA, timeout=30, **kw)
    r.raise_for_status()
    return r


def rss(src):
    feed = feedparser.parse(get(src["url"]).content)
    for e in feed.entries:
        yield {"title": e.get("title", "").strip(), "url": e.get("link"),
               "date": e.get("published") or e.get("updated"), "summary": BeautifulSoup(e.get("summary", ""), "html.parser").get_text(" ", strip=True)[:500]}


def opendatasoft(src):
    base = src["url"].rstrip("/") + "/api/explore/v2.1/catalog/datasets"
    q, offset = src.get("query"), 0
    while True:
        params = {"limit": 100, "offset": offset}
        if q:
            params["where"] = f'search("{q}")'
        res = get(base, params=params).json().get("results", [])
        for d in res:
            m = d.get("metas", {}).get("default", {})
            yield {"title": m.get("title"), "url": f'{src["url"].rstrip("/")}/explore/dataset/{d["dataset_id"]}/',
                   "date": m.get("modified"), "summary": BeautifulSoup(m.get("description") or "", "html.parser").get_text(" ", strip=True)[:500],
                   "publisher": m.get("publisher"), "records": m.get("records_count")}
        if len(res) < 100 or offset > 2000:
            break
        offset += 100


def datagouvfr(src):
    data = get("https://www.data.gouv.fr/api/1/datasets/", params={"q": src["query"], "page_size": 100}).json()
    for d in data.get("data", []):
        yield {"title": d.get("title"), "url": d.get("page"), "date": d.get("last_modified"),
               "summary": (d.get("description") or "")[:500], "publisher": (d.get("organization") or {}).get("name")}


def page(src):
    html = get(src["url"]).text
    soup = BeautifulSoup(html, "html.parser")
    host = urlparse(src["url"]).netloc
    kws = [k.lower() for k in src.get("keywords", [])]
    seen = set()
    for a in soup.find_all("a", href=True):
        url = urljoin(src["url"], a["href"]).split("#")[0]
        title = a.get_text(" ", strip=True)
        if len(title) < 12 or url in seen or not url.startswith("http"):
            continue
        if urlparse(url).netloc not in (host, "") and not url.lower().endswith((".pdf", ".xlsx", ".xls", ".csv")):
            continue
        if kws and not any(k in (title + url).lower() for k in kws):
            continue
        seen.add(url)
        yield {"title": re.sub(r"\s+", " ", title)[:300], "url": url, "date": None, "summary": ""}


HANDLERS = {"rss": rss, "opendatasoft": opendatasoft, "datagouvfr": datagouvfr, "page": page}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", nargs="*", help="ids de sources à collecter")
    ap.add_argument("--out", default=str(ROOT / "data"))
    args = ap.parse_args()

    sources = yaml.safe_load((ROOT / "sources.yaml").read_text())["sources"]
    if args.only:
        sources = [s for s in sources if s["id"] in args.only]
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    now = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")

    prev_path = out / "latest.json"
    prev = {i["id"] for i in json.loads(prev_path.read_text())["items"]} if prev_path.exists() else set()

    items, report = [], []
    for s in sources:
        try:
            got = list(HANDLERS[s["type"]](s))
            for it in got:
                it.update(source=s["id"], source_name=s["name"], category=s["category"], collected_at=now,
                          id=hashlib.sha1(f'{s["id"]}|{it["url"]}'.encode()).hexdigest()[:16])
                it["new"] = it["id"] not in prev
            items += got
            report.append({"source": s["id"], "ok": True, "items": len(got)})
            print(f"✓ {s['id']}: {len(got)}")
        except Exception as e:
            report.append({"source": s["id"], "ok": False, "error": str(e)[:200]})
            print(f"✗ {s['id']}: {e}", file=sys.stderr)
        time.sleep(1)

    (out / "latest.json").write_text(json.dumps({"collected_at": now, "report": report, "items": items}, ensure_ascii=False, indent=1))
    fields = ["new", "category", "source", "source_name", "title", "url", "date", "summary", "publisher", "collected_at", "id"]
    with open(out / "latest.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        w.writerows(items)
    new = [i for i in items if i["new"]]
    with open(out / "nouveautes.md", "w", encoding="utf-8") as f:
        f.write(f"# Nouveautés du {now[:10]}\n\n{len(new)} éléments nouveaux sur {len(items)}.\n\n")
        for i in new:
            f.write(f"- **[{i['source_name']}]** [{i['title']}]({i['url']})\n")
    print(f"{len(items)} éléments, {len(new)} nouveaux, {sum(not r['ok'] for r in report)} sources en erreur")


if __name__ == "__main__":
    main()
