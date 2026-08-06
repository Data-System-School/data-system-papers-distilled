#!/usr/bin/env python3
"""Post-process the published HTML with the two things crawlers reward: topical
interlinking and structured data.

Why this is a post-processor and not part of tools/build/generate.py: the pages
on disk have drifted ahead of that generator (the mobile TOC toggle and the
?era= breadcrumb params exist only in the published HTML). Running generate.py
today would delete those. So this script edits the published files, which are
the real source of truth, and it is *idempotent* — every block it writes is
fenced by markers and stripped before being rewritten, so it is safe to run
repeatedly, including right after someone does resync and re-run the generator.

What it adds:
  1. A "Related papers" section on each paper page. The pager already chains the
     papers chronologically, but chronological neighbours are topically random
     (LSM-tree sits next to a data-cube paper). These links follow subject
     instead — shared category first, then shared DDIA chapter — which is what
     turns 33 loose pages into a crawlable topic cluster.
  2. JSON-LD: Article + BreadcrumbList per paper, CollectionPage + ItemList on
     the two catalogue pages.

Usage: python3 tools/seo_enrich.py [--check]
       --check exits 1 if any file would change, and writes nothing.
"""
import html
import json
import pathlib
import re
import sys
import urllib.parse

HERE = pathlib.Path(__file__).resolve().parent
BUILD = HERE / 'build'
OUT = HERE.parent
BASE = 'https://datasystem.school/data-system-papers-distilled'
SCHOOL = 'https://datasystem.school/'

# Must match tools/build/generate.py — the era index is what #era-N points at.
ERAS = ['1960s–1970s', '1980s–1990s', '2000s', '2010s', '2020–2026']

MAX_RELATED = 4
START, END = '<!-- seo-enrich:start -->', '<!-- seo-enrich:end -->'
# The TOC entry is a single <li> spliced inside an existing list, so it needs its
# own fence: the block strip below would leave its indentation behind and the
# entry would stack up one copy per run.
TOC_START, TOC_END = '<!-- seo-enrich:toc -->', '<!-- /seo-enrich:toc -->'
CSS_START, CSS_END = '/* seo-enrich:start */', '/* seo-enrich:end */'

T = {
    'en': {
        'heading': 'Related papers',
        'sub': 'same territory, different angle',
        'toc': 'Related papers',
        'crumb_home': 'Papers Distilled',
        'site': 'Data System Papers — Distilled',
        'lang': 'en',
    },
    'zh': {
        'heading': '相關論文',
        'sub': '同一片領域的不同切面',
        'toc': '相關論文',
        'crumb_home': '論文精煉',
        'site': '資料系統經典論文精煉',
        'lang': 'zh-Hant',
    },
}

CSS = f'''{CSS_START}
/* "Related papers" cards. Deliberately share the .pager look — they are the same
   kind of affordance (leave this page for a neighbouring one), just chosen by
   subject rather than by date. */
.related-grid {{ display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 14px; }}
.related-grid a {{
    background: var(--paper); border: 2px solid var(--line); box-shadow: 3px 3px 0 var(--shadow);
    padding: 14px 16px; color: inherit; text-decoration: none;
    transition: transform .08s ease, box-shadow .08s ease;
}}
.related-grid a:hover {{ transform: translate(2px, 2px); box-shadow: 1px 1px 0 var(--shadow); text-decoration: none; }}
.related-grid b {{
    display: block; font-family: var(--mono); font-size: 10px; font-weight: 700;
    letter-spacing: .08em; text-transform: uppercase; color: var(--muted2); margin-bottom: 5px;
}}
.related-grid span {{ display: block; font-size: .98rem; font-weight: 700; line-height: 1.25; }}
@media (max-width: 720px) {{ .related-grid {{ grid-template-columns: 1fr; }} }}
{CSS_END}'''


def e(s):
    return html.escape(str(s), quote=True)


def load():
    reg = json.load(open(BUILD / 'registry.json', encoding='utf-8'))
    items = []
    for rec in reg:
        f = BUILD / 'papers' / f"{rec['slug']}.json"
        if f.exists():
            items.append({'rec': rec, 'd': json.load(open(f, encoding='utf-8'))})
    # Same ordering as generate.py, so "prev/next" here means what the pager means.
    items.sort(key=lambda it: (ERAS.index(it['rec']['milestone']['era']), it['rec']['tlIndex']))
    return items


def related_for(i, items):
    """Score every other paper against items[i] and return the best few.

    Same category is the strong signal (a shared subject heading); a shared DDIA
    chapter is the weaker one (adjacent territory). Chronological neighbours are
    excluded because the pager already links them — this block is only worth the
    pixels if every link in it is one the reader could not already reach.
    """
    me = items[i]['rec']['milestone']
    skip = {items[i]['rec']['slug']}
    if i:
        skip.add(items[i - 1]['rec']['slug'])
    if i + 1 < len(items):
        skip.add(items[i + 1]['rec']['slug'])

    my_ch = {c['ch'] for c in me.get('ddia', [])}
    scored = []
    for j, other in enumerate(items):
        o = other['rec']['milestone']
        if other['rec']['slug'] in skip:
            continue
        score = 3 if o['category'] == me['category'] else 0
        score += len(my_ch & {c['ch'] for c in o.get('ddia', [])})
        if score:
            # tlIndex tie-break keeps the output stable across runs.
            scored.append((-score, other['rec']['tlIndex'], j))
    scored.sort()
    return [items[j] for _, _, j in scored[:MAX_RELATED]]


def related_html(lang, rels):
    t = T[lang]
    rows = []
    for r in rels:
        ms = r['rec']['milestone'] if lang == 'en' else r['rec']['milestoneZh']
        rows.append(
            f'        <a href="{e(r["rec"]["slug"])}.html">'
            f'<b>{e(ms["category"])}</b>'
            f'<span>{e(r["d"][lang]["title"])}</span></a>'
        )
    return (f'{START}\n<section class="sec" id="related">\n'
            f'    <h2>{e(t["heading"])} <em>— {e(t["sub"])}</em></h2>\n'
            f'    <div class="related-grid">\n' + '\n'.join(rows) +
            f'\n    </div>\n</section>\n{END}\n\n')


def paper_jsonld(lang, it):
    rec, d = it['rec'], it['d']
    ms = rec['milestone'] if lang == 'en' else rec['milestoneZh']
    slug = rec['slug']
    canon = f'{BASE}/papers/{slug}.html' if lang == 'en' else f'{BASE}/zh/papers/{slug}.html'
    index = f'{BASE}/' if lang == 'en' else f'{BASE}/zh/index.html'
    era_i = ERAS.index(rec['milestone']['era'])
    era_url = f'{index}?era={urllib.parse.quote(rec["milestone"]["era"])}#era-{era_i}'
    publisher = {'@type': 'Organization', 'name': 'Data System School', 'url': SCHOOL}
    return {
        '@context': 'https://schema.org',
        '@graph': [
            {
                '@type': 'Article',
                '@id': canon + '#article',
                'headline': d[lang]['title'],
                'description': d[lang]['oneLiner'],
                'url': canon,
                'inLanguage': T[lang]['lang'],
                'about': {'@type': 'Thing', 'name': ms['category']},
                # The page is a study guide *about* the paper, not the paper —
                # isBasedOn is the honest relation, and it credits the original.
                'isBasedOn': {
                    '@type': 'ScholarlyArticle',
                    'name': d[lang]['title'],
                    'url': rec['source'],
                    **({'author': d[lang]['authors']} if d[lang].get('authors') else {}),
                },
                'isPartOf': {'@type': 'CollectionPage', '@id': index, 'name': T[lang]['site']},
                'publisher': publisher,
            },
            {
                '@type': 'BreadcrumbList',
                '@id': canon + '#breadcrumb',
                'itemListElement': [
                    {'@type': 'ListItem', 'position': 1, 'name': T[lang]['crumb_home'], 'item': index},
                    {'@type': 'ListItem', 'position': 2, 'name': ms['era'], 'item': era_url},
                    {'@type': 'ListItem', 'position': 3, 'name': d[lang]['title']},
                ],
            },
        ],
    }


def index_jsonld(lang, items):
    canon = f'{BASE}/' if lang == 'en' else f'{BASE}/zh/index.html'
    entries = []
    for n, it in enumerate(items, 1):
        slug = it['rec']['slug']
        url = f'{BASE}/papers/{slug}.html' if lang == 'en' else f'{BASE}/zh/papers/{slug}.html'
        entries.append({'@type': 'ListItem', 'position': n, 'url': url,
                        'name': it['d'][lang]['title']})
    return {
        '@context': 'https://schema.org',
        '@type': 'CollectionPage',
        '@id': canon,
        'url': canon,
        'name': T[lang]['site'],
        'inLanguage': T[lang]['lang'],
        'isPartOf': {'@type': 'WebSite', 'name': 'Data System School', 'url': SCHOOL},
        'publisher': {'@type': 'Organization', 'name': 'Data System School', 'url': SCHOOL},
        'mainEntity': {'@type': 'ItemList', 'numberOfItems': len(items),
                       'itemListElement': entries},
    }


def strip_blocks(src):
    """Remove anything this script wrote before, so a re-run replaces rather than stacks.

    Both patterns swallow exactly the whitespace their inserter adds, so strip is
    the precise inverse of apply — that is what makes a second run a no-op.
    """
    src = re.sub(re.escape(START) + r'.*?' + re.escape(END) + r'\n?\n?', '', src, flags=re.S)
    return re.sub(r'\n[ \t]*' + re.escape(TOC_START) + r'.*?' + re.escape(TOC_END),
                  '', src, flags=re.S)


def script_tag(payload):
    body = json.dumps(payload, ensure_ascii=False, indent=2)
    # </script> can't appear inside a script element; JSON-escaping the slash is
    # the standard defence and stays valid JSON.
    body = body.replace('</', '<\\/')
    return f'{START}\n<script type="application/ld+json">\n{body}\n</script>\n{END}\n'


def apply_paper(path, lang, it, rels):
    src = strip_blocks(path.read_text(encoding='utf-8'))

    block = related_html(lang, rels)
    if '<nav class="pager"' not in src:
        raise SystemExit(f'{path}: no .pager anchor to insert before')
    src = src.replace('<nav class="pager"', block + '<nav class="pager"', 1)

    # Mirror the section into the sidebar TOC so the scrollspy and the nav agree.
    toc_entry = (f'\n                    {TOC_START}'
                 f'<li><a href="#related">{e(T[lang]["toc"])}</a></li>{TOC_END}')
    src = re.sub(r'(<ul class="toc">.*?)(\n\s*</ul>)',
                 lambda m: m.group(1) + toc_entry + m.group(2), src, count=1, flags=re.S)

    src = src.replace('</head>', script_tag(paper_jsonld(lang, it)) + '</head>', 1)
    return src


def apply_index(path, lang, items):
    src = strip_blocks(path.read_text(encoding='utf-8'))
    return src.replace('</head>', script_tag(index_jsonld(lang, items)) + '</head>', 1)


def write(path, new, check, changed):
    if path.read_text(encoding='utf-8') != new:
        changed.append(path)
        if not check:
            path.write_text(new, encoding='utf-8')


def main():
    check = '--check' in sys.argv
    items = load()
    changed = []

    for lang in ('en', 'zh'):
        sub = OUT / 'papers' if lang == 'en' else OUT / 'zh' / 'papers'
        for i, it in enumerate(items):
            p = sub / f"{it['rec']['slug']}.html"
            write(p, apply_paper(p, lang, it, related_for(i, items)), check, changed)
        idx = OUT / 'index.html' if lang == 'en' else OUT / 'zh' / 'index.html'
        write(idx, apply_index(idx, lang, items), check, changed)

    css_path = OUT / 'styles.css'
    css = re.sub(re.escape(CSS_START) + r'.*?' + re.escape(CSS_END) + r'\n?',
                 '', css_path.read_text(encoding='utf-8'), flags=re.S).rstrip('\n')
    write(css_path, css + '\n\n' + CSS + '\n', check, changed)

    if check:
        print(f'{len(changed)} file(s) would change')
        return 1 if changed else 0
    print(f'enriched {len(items)} papers x 2 languages + 2 catalogues; '
          f'{len(changed)} file(s) written')
    return 0


if __name__ == '__main__':
    sys.exit(main())
