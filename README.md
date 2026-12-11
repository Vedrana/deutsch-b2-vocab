# Deutsch B2 Vocabulary

A German B2 vocabulary list with English translations, plus a flashcard web app to practise it.

**Try it: [vedrana.github.io/deutsch-b2-vocab](https://vedrana.github.io/deutsch-b2-vocab)**

**What's inside**

- `b2-wortschatz.md`: one A–Z word list merged from five public B2 textbook lists (Hueber and Klett), with articles, plurals, verb forms and example sentences.
- `b2-wortschatz-translations.md`: the same list with an English translation for each entry. The translations were written by an LLM and cross-checked against Wiktionary and DWDS.
- `docs/`: the flashcard site. It reveals each field step by step and saves your progress in the browser.
- `tools/`: Python scripts that build the lists, translations and cards.

**Known limits:** the lists were generated from PDFs, so some spelling variants and layout errors remain.

The sections below give the details.

## The word list

`b2-wortschatz.md` is one alphabetical list (A–Z) combining five public German B2 word lists. There are no translations.

## Sources

| Tag | Document |
|---|---|
| AD | Hueber, *Akademie Deutsch B2+*, Wortliste (Band 4, chapters 28 and up only) |
| V1 | Hueber, *Vielfalt B2.1*, Glossar |
| V2 | Hueber, *Vielfalt B2.2*, Glossar |
| SI | Hueber, *Sicher! B2*, Lernwortschatz |
| AS | Klett, *Aspekte neu B2*, Wortliste |

## What each entry contains

- The headword, with the article for nouns.
- Grammar from the sources: plural (written out in full), singular-only nouns, verb forms (Präsens, Präteritum, Perfekt), separable verbs (`|`), vowel change, reflexive use, and the case or preposition a verb takes.
- Every example sentence or usage phrase found in any source.
- Source tags (`[AD, SI, AS]`) showing where each entry and example came from.

## Limitations

- Words are merged by exact headword, so spelling variants can appear twice.
- A verb is marked separable only if a source shows it.
- Generated from the PDFs by script, so some line-wrap or layout errors may remain.

## Translations (work in progress)

`b2-wortschatz-translations.md` is a copy of the list with an English translation appended to each entry (`→ translation`). The original list is left unchanged.

Pipeline (scripts in `tools/`, caches in `.cache/`, which is not committed):

1. `parse_wordlist.py` reads `b2-wortschatz.md` and picks a lookup lemma per entry.
2. `fetch_wiktionary.py` downloads English Wiktionary entries per lemma from kaikki.org.
3. `fetch_dwds.py` downloads DWDS article summaries (German definitions, about 1 request per second). Lemmas that need a second opinion are fetched first.
4. Translations were written by an LLM without looking at the other sources (so the comparison is independent).
5. `build_translations.py` compares them. `✓` = shares meaning words with a Wiktionary gloss; `⚠` = needs a human look (no overlap, gender mismatch, or LLM unsure), with a `Check:` line showing Wiktionary/DWDS wording; `·` = no Wiktionary or DWDS entry (mostly phrases and compounds), LLM only.
6. Every non-`✓` entry went through a second review pass that compared the LLM translation with Wiktionary and DWDS side by side and kept, corrected or flagged it. Review output is in `.cache/review_out/`.

`✓` is a weak check: one shared word counts as agreement. It catches wrong senses and wrong genders, not missing senses or nuance.

## Flashcard app

`docs/` is a static flashcard site for GitHub Pages (Settings → Pages → Deploy from branch → `main` / `/docs`). It shows a random ✓ entry that has an example, and each field (translation, article and plural, or Präsens/Präteritum/Perfekt) stays hidden until you reveal it. Progress (missed / known counts) is stored in the browser's `localStorage`; "Copy progress" and "Paste progress" move it between devices.

- `python3 tools/build_cards.py` regenerates `docs/cards.json` from `b2-wortschatz-translations.md`. Verb forms missing from the list are downloaded from Wiktionary into `.cache/wikt/` (about a minute the first time).
- Cards with a lookup lemma (`lm`) have a "DWDS definition" row, hidden like the other fields (it has its own Reveal button, or press `D`; "Reveal all" skips it). Revealing it loads the DWDS article for that lemma in an iframe straight from dwds.de, so no DWDS text is copied or stored in this repo. The article also shows the article and plural, so reveal those first if you are testing yourself.
- Preview locally: `python3 -m http.server -d docs`, then open http://localhost:8000.
