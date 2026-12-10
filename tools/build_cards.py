"""Build docs/cards.json for the flashcard app.

Reads b2-wortschatz-translations.md and keeps entries that are marked ✓ and have at least one
example sentence or usage phrase. Verb forms missing from the list (regular verbs) are taken from
Wiktionary (kaikki.org) via fetch_wiktionary.py; only the lemmas that are needed get downloaded
into .cache/wikt/.
"""
import json, pathlib, re, sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import fetch_wiktionary as fw  # noqa: E402
from parse_wordlist import lookup_lemma  # noqa: E402

ROOT = HERE.parent
SRC = ROOT / "b2-wortschatz-translations.md"
OUT = ROOT / "docs" / "cards.json"

ENTRY = re.compile(r"^- \*\*(?P<head>.+?)\*\*(?P<gram>.*?) `\[(?P<src>[^`]*)\]` → \*\*(?P<tr>.+)\*\* (?P<st>\S)$")
ARTICLE = re.compile(r"^((?:der|die|das)(?:/(?:der|die|das))*)\s+", re.I)
SRC_TAG = re.compile(r"\s*`\[[^`]*\]`\s*$")


def parse_md():
    cur = None
    entries = []
    for line in SRC.read_text(encoding="utf-8").splitlines():
        m = ENTRY.match(line)
        if m:
            cur = {**m.groupdict(), "ex": []}
            entries.append(cur)
        elif line.startswith("- **"):
            cur = None
        elif cur is not None and line.startswith("  - ") and not line.startswith("  - Check:"):
            cur["ex"].append(SRC_TAG.sub("", line[4:]).strip())
    return entries


def is_sentence(x):
    return x[:1].isupper() and x.endswith((".", "!", "?", '"', "“", "”"))


def grammar_parts(gram):
    return [p.strip() for p in gram.lstrip(" —").split(";") if p.strip()]


def wikt_verb_forms(lemma):
    fw.fetch(lemma)
    path = fw.CACHE / (lemma.replace("/", "_") + ".json")
    try:
        rows = json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return {}
    for r in rows:
        if (r.get("pos") or "").lower() != "verb":
            continue
        head = " ".join(h for h in r.get("head", []) if h)
        pp = re.search(r"past participle ([^,)]+)", head)
        if not pp:
            continue
        past = re.search(r"past tense ([^,)]+)", head)
        pres = re.search(r"third-person singular present ([^,)]+)", head)
        aux = re.search(r"auxiliary ([^,)]+)", head)
        out = {"pp": pp.group(1).strip()}
        if past:
            out["pt"] = past.group(1).strip()
        if pres and re.search(r"\b(strong|irregular|mixed)\b", head):
            out["pr"] = pres.group(1).strip()
        if aux:
            a = aux.group(1).strip()
            out["aux"] = "hat / ist" if "haben" in a and "sein" in a else ("ist" if "sein" in a else "hat")
        return out
    return {}


def build_card(e):
    head, gram, tr = e["head"], e["gram"], e["tr"]
    parts = grammar_parts(gram)
    art = ARTICLE.match(head)
    # some verb phrases are labelled Nomen in the list ("die Angst nehmen"); the translation tells them apart
    is_verb = tr.startswith("to ") or "Verb" in parts
    is_noun = not is_verb and ("Nomen" in parts or bool(art))
    ex = sorted(e["ex"], key=lambda x: not is_sentence(x))[:3]
    card = {"de": head, "en": tr, "ex": ex}

    if is_noun:
        card["pos"] = "noun"
        if art:
            card["de"] = head[art.end():]
            card["art"] = art.group(1).lower()
        pl = next((p[4:].strip() for p in parts if p.startswith("Pl.:")), None)
        if pl:
            card["pl"] = pl
        elif any(p in ("nur Singular", "kein Plural") or p.endswith("nur Sg.") for p in parts):
            card["pl"] = "– (kein Plural)"
        elif "nur Plural" in parts:
            card["pl"] = "nur Plural"
    elif is_verb:
        card["pos"] = "verb"
        for p in parts:
            for key, field in (("Präsens:", "pr"), ("Präteritum:", "pt"), ("Perfekt:", "pf")):
                if p.startswith(key):
                    card[field] = p[len(key):].strip()
        if "pf" not in card or "pt" not in card:
            lemma = lookup_lemma(head)
            w = wikt_verb_forms(lemma) if lemma else {}
            if w:
                card.setdefault("pt", w.get("pt"))
                if "pf" not in card and w.get("aux"):
                    card["pf"] = f"{w['aux']} {w['pp']}"
                if "pr" not in card and w.get("pr"):
                    card["pr"] = w["pr"]
        card = {k: v for k, v in card.items() if v}
    else:
        card["pos"] = "other"
    lemma = lookup_lemma(head)
    if lemma:
        card["lm"] = lemma  # dictionary lookup form, used for the DWDS link
    return card


def main():
    entries = [e for e in parse_md() if e["st"] == "✓" and e["ex"]]
    cards = [build_card(e) for e in entries]
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps(cards, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    by_pos = {}
    for c in cards:
        by_pos[c["pos"]] = by_pos.get(c["pos"], 0) + 1
    no_forms = [c["de"] for c in cards if c["pos"] == "verb" and "pt" not in c and "pf" not in c]
    print(len(cards), "cards", by_pos)
    print(len(no_forms), "verbs without Präteritum/Perfekt:", ", ".join(no_forms[:25]))


if __name__ == "__main__":
    main()
