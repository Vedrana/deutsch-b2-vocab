"""Fetch DWDS dictionary article summaries (meanings + grammar line) for each lemma.

Polite: single thread, ~1 request/second, descriptive User-Agent, on-disk cache.
Cache: .cache/dwds/<lemma>.json
"""
import html, json, pathlib, re, time, urllib.parse, urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
CACHE = ROOT / ".cache" / "dwds"
CACHE.mkdir(parents=True, exist_ok=True)
UA = "deutsch-b2-vocab-study/0.1 (personal vocabulary checking; low rate)"
DELAY = 1.0


def text(fragment):
    t = re.sub(r"<[^>]+>", " ", fragment)
    return re.sub(r"\s+", " ", html.unescape(t)).strip()


def parse(page):
    out = {"entries": []}
    # one block per homograph heading in the overview, else single article
    for m in re.finditer(r'<div class="bedeutungsuebersicht">(.*?)</div>', page, re.S):
        out["entries"].append({"meanings": text(m.group(1).replace("<li>", " ¶ "))})
    if not out["entries"]:
        defs = [text(d) for d in re.findall(r'class="dwdswb-definition"[^>]*>(.*?)</span>', page, re.S)]
        if defs:
            out["entries"].append({"meanings": " ¶ ".join(defs[:8])})
    gram = [text(x) for x in re.findall(r'<div class="dwdswb-ft-blocktext">(.*?)</div>', page, re.S)][:3]
    out["grammar"] = gram
    heads = [text(x) for x in re.findall(r'<h1 class="dwdswb-ft-lemmaansatz">(.*?)</h1>', page, re.S)]
    out["heads"] = heads
    return out


def fetch(w):
    f = CACHE / (w.replace("/", "_") + ".json")
    if f.exists():
        return False
    url = "https://www.dwds.de/wb/" + urllib.parse.quote(w)
    for attempt in range(3):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=30) as r:
                page = r.read().decode("utf-8")
            data = parse(page)
            data["url"] = url
            f.write_text(json.dumps(data, ensure_ascii=False))
            return True
        except urllib.error.HTTPError as e:
            if e.code == 404:
                f.write_text(json.dumps({"entries": [], "url": url, "missing": True}))
                return True
            time.sleep(5 * (attempt + 1))
        except Exception:
            time.sleep(5 * (attempt + 1))
    return True


def main():
    entries = json.load(open(ROOT / ".cache" / "entries.json"))
    words = sorted({e["lemma"] for e in entries if e["lemma"]})
    prio = ROOT / ".cache" / "dwds_priority.txt"  # lemmas needing a second opinion go first
    if prio.exists():
        first = [w for w in prio.read_text(encoding="utf-8").split("\n") if w]
        words = first + [w for w in words if w not in set(first)]
    for i, w in enumerate(words, 1):
        if fetch(w):
            time.sleep(DELAY)
        if i % 100 == 0:
            print(i, "/", len(words), flush=True)
    print("done")


if __name__ == "__main__":
    main()
