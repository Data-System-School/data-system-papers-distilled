# Build tooling

The site is static HTML with no runtime dependencies, but there are 68 pages of it
(33 papers × 2 languages, plus 2 catalogues), so the HTML is **generated** rather
than hand-maintained. Editing a page directly works, but the next build overwrites
it — change the JSON instead.

## Files

| File | What it is |
| --- | --- |
| `papers/<slug>.json` | The distilled content for one paper, English + Traditional Chinese. **This is the source of truth for page content.** |
| `registry.json` | Per-paper metadata: source PDF URL, and the matching Data System Timeline milestone (era, category, problem/solution/impact, DDIA chapters) |
| `generate.py` | Renders every page from the two above |
| `validate.py` | Schema + parallel-structure + Simplified-character checks on `papers/*.json` |
| `DISTILLATION-BRIEF.md` | The brief each paper was distilled against — the rules that keep the pages consistent and grounded |

## Usage

```bash
python3 tools/build/validate.py     # check the JSON before building
python3 tools/build/generate.py     # write index.html, zh/, papers/, sitemap.xml
```

`generate.py` writes into the repository root and exits non-zero if any paper in
`registry.json` has no matching JSON file (it still builds the rest).

## Editing content

Fix a paper by editing `papers/<slug>.json` and re-running the two commands. The
schema is documented in `DISTILLATION-BRIEF.md`; `validate.py` enforces it,
including that the `en` and `zh` arrays stay the same length element for element —
the two languages are parallel versions of one page, not independent documents.

## Adding a paper

1. Add an entry to `registry.json` with the slug, source PDF URL, and the timeline
   milestone fields (copy them from the timeline repo's `index.html` / `zh/index.html`).
2. Read the paper's PDF end to end and write `papers/<slug>.json` following
   `DISTILLATION-BRIEF.md`.
3. Run `validate.py`, then `generate.py`.

The prev/next pagers, the catalogue grouping, the era counts, the category filter
and the sitemap all derive from `registry.json`, so nothing else needs touching.
