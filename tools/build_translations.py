"""Build b2-wortschatz-translations.md.

Inputs (all in .cache/): entries.json, llm_out/*.tsv (LLM translations),
wikt/<lemma>.json (Wiktionary via kaikki.org), dwds/<lemma>.json (DWDS).
Optional: review_out/*.tsv (id, final translation, verdict, reason) from the review pass
that compared the LLM output with Wiktionary + DWDS for every non-✓ entry.

Each entry line of b2-wortschatz.md is copied unchanged and extended with
` → translation` and a status marker:
  ✓  LLM translation agrees with Wiktionary, or was kept/corrected in the review pass
  ⚠  unresolved: see the `Check:` line under the entry
  ·  no Wiktionary entry found (LLM only; DWDS shown if available)
"""
import json, pathlib, re

ROOT = pathlib.Path(__file__).resolve().parent.parent
CACHE = ROOT / ".cache"
SRC = ROOT / "b2-wortschatz.md"
OUT = ROOT / "b2-wortschatz-translations.md"

STOP = {"to", "a", "an", "the", "of", "or", "and", "in", "on", "for", "with", "be", "is", "something",
        "someone", "one", "oneself", "by", "at", "as", "from", "e.g", "eg", "not", "that", "it", "its",
        "colloquial", "formal", "especially", "often", "usually", "informal", "ugs", "austrian", "swiss"}
GENDER = {"masculine": "der", "feminine": "die", "neuter": "das"}
POS_MAP = {"noun": {"noun", "name"}, "verb": {"verb"},
           "other": {"adj", "adv", "prep", "conj", "intj", "phrase", "particle", "num", "pron", "det", "adjective", "adverb", "preposition", "conjunction", "interjection", "proverb", "prep_phrase", "article", "participle"}}


def stem(w):
    return w[:5]


def tokens(text):
    out = set()
    for w in re.findall(r"[a-zäöüß]+", text.lower()):
        if w not in STOP and len(w) > 2:
            out.add(stem(w))
    return out


def load(path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return None


def check_entry(e, llm):
    """Return (status, notes list)."""
    notes = []
    lemma = e["lemma"]
    wik = load(CACHE / "wikt" / (lemma.replace("/", "_") + ".json")) if lemma else None
    dw = load(CACHE / "dwds" / (lemma.replace("/", "_") + ".json")) if lemma else None

    rows = []
    if wik:
        want = POS_MAP[e["pos"]]
        rows = [r for r in wik if (r["pos"] or "").lower() in want] or wik
    glosses = [g for r in rows for s in r["senses"] for g in s["glosses"]]

    status = "·"
    if glosses:
        gl_tokens = tokens(" ".join(glosses))
        llm_tokens = tokens(re.sub(r"\[\?\]", "", llm))
        overlap = llm_tokens & gl_tokens
        status = "✓" if overlap else "⚠"
        if not overlap:
            notes.append("Wiktionary: " + "; ".join(dict.fromkeys(glosses))[:220])
        # gender check for nouns
        if e["pos"] == "noun" and e["article"]:
            arts = {GENDER[t] for r in rows for t in r["tags"] if t in GENDER}
            have = set(re.findall(r"\b(der|die|das)\b", e["article"].lower()))
            if arts and not (arts & have) and not re.search(r"/|Plural", e["article"]):
                status = "⚠"
                notes.append(f"Gender: list says {e['article']}, Wiktionary says {'/'.join(sorted(arts))}")
    if "[?]" in llm and status == "✓":
        status = "⚠"
        notes.append("LLM was unsure")
    if dw and dw.get("entries"):
        mean = " | ".join(m["meanings"].replace("¶", "·").strip(" ·") for m in dw["entries"])[:300]
        if status != "✓":
            notes.append("DWDS: " + mean)
    elif status == "·" and "[?]" in llm:
        notes.append("LLM was unsure and no source found")
    return status, notes


def main():
    entries = json.loads((CACHE / "entries.json").read_text(encoding="utf-8"))
    llm = {}
    for f in sorted((CACHE / "llm_out").glob("*.tsv")):
        for line in f.read_text(encoding="utf-8").splitlines():
            if "\t" in line:
                i, t = line.split("\t", 1)
                llm[int(i)] = t.strip()
    reviewed = {}  # id -> (translation, verdict, reason)
    for f in sorted((CACHE / "review_out").glob("*.tsv")):
        for line in f.read_text(encoding="utf-8").splitlines():
            parts = line.split("\t")
            if len(parts) >= 3 and parts[0].isdigit():
                reviewed[int(parts[0])] = (parts[1].strip(), parts[2].strip(), parts[3].strip() if len(parts) > 3 else "")

    by_line = {e["line"]: e for e in entries}
    by_id = {e["id"]: e for e in entries}
    flagged = []
    counts = {"✓": 0, "⚠": 0, "·": 0, "missing": 0}
    out = []
    pending_notes = []
    lines = SRC.read_text(encoding="utf-8").splitlines()
    for no, line in enumerate(lines, 1):
        e = by_line.get(no)
        if e is None:
            out.append(line)
            continue
        tr = llm.get(e["id"])
        if tr is None:
            counts["missing"] += 1
            out.append(line)
            continue
        status, notes = check_entry(e, tr)
        if e["id"] in reviewed:
            tr, verdict, reason = reviewed[e["id"]]
            has_source = status != "·" or any(n.startswith("DWDS") for n in notes)
            if verdict == "keep":
                status = "✓" if has_source else "·"
                notes = [f"Reviewed: {reason}"] if "GENDER" in reason else []
            else:
                status = "✓" if verdict == "changed" else "⚠"
                notes = ([f"Reviewed ({verdict}): {reason}"] if reason else [f"Reviewed ({verdict})"]) + (notes if verdict == "unsure" else [])
        counts[status] += 1
        if status != "✓":
            flagged.append(e["id"])
        out.append(f"{line} → **{tr}** {status}")
        for n in notes:
            out.append(f"  - Check: {n}")
        # keep example sub-bullets after the check lines (they follow naturally)
    prio = sorted({by_id[i]["lemma"] for i in flagged if by_id[i]["lemma"]})
    (CACHE / "dwds_priority.txt").write_text("\n".join(prio), encoding="utf-8")
    header = [
        "# Deutsch B2 – Wortliste mit Übersetzungen (work in progress)",
        "",
        "Copy of `b2-wortschatz.md` with an English translation appended to every entry (`→ translation`).",
        "Translations are LLM-generated and then compared against Wiktionary (via kaikki.org) and DWDS.",
        "",
        "| Marker | Meaning |",
        "|---|---|",
        "| ✓ | Translation shares meaning words with a Wiktionary gloss, or was checked against Wiktionary and DWDS in the review pass (`Reviewed (changed)` lines show what was corrected) |",
        "| ⚠ | Still unconfirmed after the review pass: the `Check:` line says why and shows Wiktionary and DWDS wording |",
        "| · | No Wiktionary or DWDS entry found for the lemma (mostly phrases, compounds, inflected forms); LLM translation plus a second LLM review only, so verify by hand |",
        "",
        f"Status: {counts['✓']} ✓ · {counts['⚠']} ⚠ · {counts['·']} · · {counts['missing']} not yet translated",
        "",
        "---",
        "",
    ]
    # drop the original title/intro (everything before the first '## ' heading) and use our header
    start = next(i for i, l in enumerate(out) if l.startswith("## "))
    OUT.write_text("\n".join(header + out[start:]) + "\n", encoding="utf-8")
    print(counts)


if __name__ == "__main__":
    main()
