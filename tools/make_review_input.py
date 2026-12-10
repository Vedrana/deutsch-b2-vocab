"""Write .cache/review_in/NN.tsv for entries not marked ✓, with all three sources side by side."""
import json, pathlib, re, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import build_translations as b

CACHE = b.CACHE
entries = json.loads((CACHE / "entries.json").read_text(encoding="utf-8"))
llm = {}
for f in sorted((CACHE / "llm_out").glob("*.tsv")):
    for line in f.read_text(encoding="utf-8").splitlines():
        i, t = line.split("\t", 1)
        llm[int(i)] = t.strip()
rows = []
for e in entries:
    status, notes = b.check_entry(e, llm[e["id"]])
    if status == "✓":
        continue
    lem = e["lemma"]
    wik = b.load(CACHE / "wikt" / (lem.replace("/", "_") + ".json")) if lem else None
    gl = []
    if wik:
        for r in wik[:3]:
            g = "; ".join(g for s in r["senses"][:6] for g in s["glosses"][:1])
            gl.append(f"[{r['pos']}] {g}"[:260])
    dw = b.load(CACHE / "dwds" / (lem.replace("/", "_") + ".json")) if lem else None
    dm = " | ".join(m["meanings"].replace("¶", "·").strip(" ·") for m in dw["entries"])[:300] if dw and dw.get("entries") else ""
    gender = [n for n in notes if n.startswith("Gender")]
    rows.append("\t".join([str(e["id"]), e["head"], e["grammar"], " || ".join(e["examples"][:2]), llm[e["id"]],
                           " ## ".join(gl) or "-", dm or "-", gender[0] if gender else "-"]))
out = CACHE / "review_in"
out.mkdir(exist_ok=True)
(CACHE / "review_out").mkdir(exist_ok=True)
B = 215
for n in range(0, len(rows), B):
    (out / f"{n // B:02d}.tsv").write_text("\n".join(rows[n:n + B]) + "\n", encoding="utf-8")
print(len(rows), "rows,", (len(rows) + B - 1) // B, "files")
