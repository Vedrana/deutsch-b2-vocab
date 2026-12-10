"""Parse b2-wortschatz.md into .cache/entries.json (one record per entry)."""
import json, re, pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / "b2-wortschatz.md"
OUT = ROOT / ".cache" / "entries.json"

FUNCTION_WORDS = {"am", "an", "auf", "aus", "bei", "durch", "für", "gegen", "im", "in", "mit", "nach", "ohne", "um",
                  "unter", "von", "vor", "zu", "zum", "zur", "über", "ums", "ins", "beim", "vom", "hin", "her", "ab",
                  "es", "man", "sich", "kein", "keine", "nicht", "so", "wie", "als", "was", "wer"}
ART = re.compile(r"^(?:(?:der|die|das)(?:/(?:der|die|das))*)\s+", re.I)
PREP = re.compile(r"\s*\+\s*(Akk|Dat|Gen|D)\.?.*$")


def lookup_lemma(head):
    """Best single-word lemma for dictionary lookup, or None for phrases."""
    h = head.strip()
    h = PREP.sub("", h)
    h = re.sub(r"\(.*?\)", "", h).strip()
    is_noun = bool(ART.match(h))
    h = ART.sub("", h)
    h = re.sub(r"^(sich|jdn\.?|jdm\.?|etw\.?)\s+", "", h)
    if is_noun:
        h = h.split("/")[0].split(" ")[0]
        h = re.sub(r"[-–]$", "", h)
        return h or None
    toks = h.split()
    if not toks:
        return None
    # verbs: first token (separable prefix joined), ignore trailing prepositions
    first = toks[0].replace("|", "")
    if len(toks) > 1 and first.lower() in FUNCTION_WORDS:
        return None  # idiomatic phrase such as "am Herzen liegen"
    if "/" in first or "…" in first or first.endswith("-"):
        return None
    return first


def main():
    entries = []
    lines = SRC.read_text(encoding="utf-8").splitlines()
    cur = None
    for no, line in enumerate(lines, 1):
        m = re.match(r"^- \*\*(.+?)\*\*(.*)$", line)
        if m:
            head, rest = m.group(1), m.group(2)
            gram = re.sub(r"\s*`\[[^`]*\]`\s*$", "", rest).lstrip(" —").strip()
            src = re.search(r"`\[([^`]*)\]`\s*$", rest)
            am = ART.match(head)
            pm = re.search(r"Pl\.: ([^;`]+)", gram)
            cur = {
                "id": len(entries),
                "line": no,
                "head": head,
                "grammar": gram,
                "sources": src.group(1) if src else "",
                "pos": "noun" if "Nomen" in gram else ("verb" if "Verb" in gram else "other"),
                "article": am.group(0).strip() if am else None,
                "plural": pm.group(1).strip() if pm else None,
                "lemma": lookup_lemma(head),
                "examples": [],
            }
            if cur["pos"] != "noun" and cur["article"]:
                cur["lemma"] = None  # article + verb/phrase, e.g. "die Zeit ein|teilen"
            entries.append(cur)
        elif re.match(r"^  - ", line) and cur is not None:
            cur["examples"].append(re.sub(r"\s*`\[[^`]*\]`\s*$", "", line[4:]).strip())
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps(entries, ensure_ascii=False, indent=0), encoding="utf-8")
    print(len(entries), "entries;", sum(1 for e in entries if e["lemma"]), "with lemma")


if __name__ == "__main__":
    main()
