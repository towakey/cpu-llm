"""Fetch random Japanese Wikipedia article intros into data/japanese_wiki/input.txt."""
import json
import time
import urllib.request
from pathlib import Path

DST = Path(__file__).parent / "data" / "japanese_wiki"
BATCHES = 12


def fetch_batch():
    url = (
        "https://ja.wikipedia.org/w/api.php?action=query&format=json"
        "&prop=extracts&exintro&explaintext&redirects=1"
        "&generator=random&grnnamespace=0&grnlimit=50"
    )
    req = urllib.request.Request(url, headers={"User-Agent": "cpu-llm-research/1.0"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = json.loads(resp.read())
    return [p["extract"] for p in data.get("query", {}).get("pages", {}).values() if len(p.get("extract", "")) > 100]


def main():
    DST.mkdir(parents=True, exist_ok=True)
    texts = []
    for i in range(BATCHES):
        try:
            texts.extend(fetch_batch())
        except Exception as exc:
            print("batch error", i, exc)
        time.sleep(1)
    body = "\n\n".join(t.replace("\n", " ") for t in texts)
    (DST / "input.txt").write_text(body + "\n", encoding="utf-8")
    print({"articles": len(texts), "chars": len(body)})


if __name__ == "__main__":
    main()
