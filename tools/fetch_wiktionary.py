"""Fetch per-word German entries from kaikki.org (English Wiktionary, parsed by wiktextract).

Cache: .cache/wikt/<lemma>.json  (list of entries with pos, senses/glosses, gender, forms).
"""
import json, pathlib, sys, time, urllib.parse, urllib.request, concurrent.futures as cf

ROOT = pathlib.Path(__file__).resolve().parent.parent
CACHE = ROOT / ".cache" / "wikt"
CACHE.mkdir(parents=True, exist_ok=True)
UA = "deutsch-b2-vocab-study/0.1 (personal vocabulary checking)"


def url_for(w):
    # kaikki layout: /dictionary/German/meaning/<first>/<first two>/<word>.jsonl
    first = w[0]
    two = w[:2]
    q = urllib.parse.quote
    return f"https://kaikki.org/dictionary/German/meaning/{q(first)}/{q(two)}/{q(w)}.jsonl"


def keep(e):
    return {
        "pos": e.get("pos"),
        "word": e.get("word"),
        "tags": sorted({t for s in e.get("senses", []) for t in s.get("tags", [])}),
        "head": [h.get("expansion") for h in e.get("head_templates", [])],
        "forms": [f.get("form") for f in e.get("forms", [])][:12],
        "senses": [
            {"glosses": s.get("glosses", []), "tags": s.get("tags", [])}
            for s in e.get("senses", []) if s.get("glosses")
        ],
    }


def fetch(w):
    f = CACHE / (w.replace("/", "_") + ".json")
    if f.exists():
        return w, "cached"
    for attempt in range(3):
        try:
            req = urllib.request.Request(url_for(w), headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=30) as r:
                rows = [keep(json.loads(l)) for l in r.read().decode("utf-8").splitlines() if l.strip()]
            f.write_text(json.dumps(rows, ensure_ascii=False))
            return w, len(rows)
        except urllib.error.HTTPError as e:
            if e.code == 404:
                f.write_text("[]")
                return w, 0
            time.sleep(2 * (attempt + 1))
        except Exception:
            time.sleep(2 * (attempt + 1))
    return w, "error"


def main():
    entries = json.load(open(ROOT / ".cache" / "entries.json"))
    words = sorted({e["lemma"] for e in entries if e["lemma"]})
    done = err = 0
    with cf.ThreadPoolExecutor(4) as ex:
        for w, r in ex.map(fetch, words):
            done += 1
            if r == "error":
                err += 1
            if done % 200 == 0:
                print(done, "/", len(words), "errors", err, flush=True)
    print("done", done, "errors", err)


if __name__ == "__main__":
    main()
