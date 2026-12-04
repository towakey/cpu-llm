"""Fetch a small modern-Japanese pilot corpus from Japanese Wikipedia (CC BY-SA).

Rate-limit friendly: batches 10 titles per extract request, exponential backoff.
"""
import json
import time
import urllib.parse
import urllib.request
from pathlib import Path

OUT = Path(__file__).parent / "data" / "wiki_ja"
OUT.mkdir(parents=True, exist_ok=True)

API = "https://ja.wikipedia.org/w/api.php"
UA = {"User-Agent": "cpu-llm-research/0.1 (https://github.com/towakey/cpu-llm)"}


def api_get(params, retries=5):
    params = dict(params)
    params.setdefault("maxlag", 5)
    url = API + "?" + urllib.parse.urlencode(params)
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=30) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except Exception as e:
            wait = 5 * (attempt + 1)
            print(f"  retry in {wait}s ({type(e).__name__})", flush=True)
            time.sleep(wait)
    return {}


def main():
    target_bytes = 500_000
    articles = []
    total = 0
    batches = 0
    while total < target_bytes and batches < 30:
        batches += 1
        rnd = api_get({
            "action": "query", "list": "random", "rnnamespace": 0, "rnlimit": 10, "format": "json",
        })
        titles = [p["title"] for p in rnd.get("query", {}).get("random", [])]
        if not titles:
            continue
        time.sleep(2.0)
        data = api_get({
            "action": "query", "prop": "extracts", "explaintext": 1,
            "titles": "|".join(titles), "format": "json", "redirects": 1, "exlimit": 10,
        })
        for page in data.get("query", {}).get("pages", {}).values():
            text = page.get("extract", "")
            if len(text) < 400:
                continue
            articles.append({"title": page.get("title", "?"), "text": text})
            total += len(text.encode("utf-8"))
        print(f"[{total/1e6:.2f}MB] batch {batches}: {len(articles)} articles", flush=True)
        time.sleep(3.0)

    out = OUT / "articles.json"
    out.write_text(json.dumps(articles, ensure_ascii=False), encoding="utf-8")
    print(f"saved {len(articles)} articles, {total/1e6:.2f}MB total")


if __name__ == "__main__":
    main()
