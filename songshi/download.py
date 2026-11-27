"""Download all 496 juan of the Songshi (宋史) from Chinese Wikisource
via the MediaWiki API, and cache the raw wikitext.

Pages are 宋史/卷001 ... 宋史/卷496 (zero-padded to 3 digits).
Output: data/raw_pages.json.
"""
import json
import time
import urllib.parse
import urllib.request
from pathlib import Path

HERE = Path(__file__).parent
OUT = HERE / "data" / "raw_pages.json"
N_JUAN = 496
UA = {"User-Agent": "DH-research/1.0 (student collocation analysis)"}


def api(params):
    url = "https://zh.wikisource.org/w/api.php?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers=UA)
    return json.load(urllib.request.urlopen(req))


def fetch(titles):
    pages = {}
    for i in range(0, len(titles), 50):
        batch = titles[i:i + 50]
        d = api({"action": "query", "prop": "revisions", "rvprop": "content",
                 "rvslots": "main", "format": "json",
                 "titles": "|".join(batch)})
        for _, p in d["query"]["pages"].items():
            if "revisions" in p:
                pages[p["title"]] = p["revisions"][0]["slots"]["main"]["*"]
        print(f"{min(i+50, len(titles))}/{len(titles)} juan fetched",
              flush=True)
        time.sleep(2)
    return pages


def main():
    titles = [f"宋史/卷{n:03d}" for n in range(1, N_JUAN + 1)]
    pages = fetch(titles)
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps(pages, ensure_ascii=False), encoding="utf-8")
    chars = sum(len(w) for w in pages.values())
    print(f"wrote {OUT}: {len(pages)} juan, {chars} wikitext chars")


if __name__ == "__main__":
    main()
