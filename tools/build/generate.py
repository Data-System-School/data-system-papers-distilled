#!/usr/bin/env python3
"""Build the Data System Papers — Distilled static site.

Reads registry.json (timeline linkage) + distilled/<slug>.json (the per-paper
distillations produced from the source PDFs) and writes:

    index.html                 English catalogue
    zh/index.html              Traditional Chinese catalogue
    papers/<slug>.html         English distilled page
    zh/papers/<slug>.html      Traditional Chinese distilled page
"""
import json, os, re, html, sys, pathlib

HERE = pathlib.Path(__file__).resolve().parent
OUT  = HERE.parent.parent
BASE = 'https://datasystem.school/data-system-papers-distilled'
TIMELINE = {'en': 'https://datasystem.school/data-system-timeline',
            'zh': 'https://datasystem.school/data-system-timeline/zh/index.html'}
SCHOOL = 'https://datasystem.school/'

e = lambda s: html.escape(str(s or ''), quote=True)

ERAS = ['1960s–1970s', '1980s–1990s', '2000s', '2010s', '2020–2026']
ERA_LABEL = {
    'en': {'1960s–1970s': 'Foundations', '1980s–1990s': 'Hardening the core',
           '2000s': 'The web-scale break', '2010s': 'Cloud, streams and consensus',
           '2020–2026': 'Lakehouse and the AI-native era'},
    'zh': {'1960s–1970s': '奠基年代', '1980s–1990s': '打磨核心',
           '2000s': '網路規模的斷裂點', '2010s': '雲端、串流與共識',
           '2020–2026': 'Lakehouse 與 AI 原生時代'},
}

T = {
 'en': {
  'lang_attr': 'en', 'site': 'Data System Papers — Distilled',
  'site_short': 'Papers Distilled',
  'tagline': 'Every foundational data-systems paper on the Data System Timeline, read end to end and distilled into one page you can actually finish.',
  'meta_desc': 'Distilled study guides for {n} foundational data-systems papers — the relational model, B-trees, ARIES, Paxos, MapReduce, Spanner, Raft, Snowflake, Lakehouse and more. Each read from the original PDF.',
  'kicker_index': 'Data System School · Papers Distilled',
  'h1': 'The papers, distilled',
  'stat_papers': 'Papers', 'stat_eras': 'Eras', 'stat_cats': 'Categories', 'stat_langs': 'Languages',
  'search_ph': 'Search papers, authors, ideas…',
  'all_eras': 'All eras', 'all_cats': 'All categories', 'reset': 'Reset',
  'timeline_btn': 'Timeline', 'school_btn': 'Data System School', 'read': 'Read',
  'no_results': 'No papers match those filters.',
  'skip': 'Skip to content',
  'crumb_home': 'Papers Distilled',
  'kicker_paper': 'Paper distilled',
  'read_original': 'Read the original PDF',
  'back_to_index': 'All papers',
  'authors': 'Authors', 'venue': 'Venue', 'year': 'Year', 'source': 'Source',
  'sec_tldr': 'In one breath', 'sec_tldr_sub': 'the whole paper, compressed',
  'sec_context': 'Before this paper', 'sec_context_sub': 'the world it landed in',
  'sec_problem': 'The problem', 'sec_problem_sub': 'what was actually breaking',
  'sec_ideas': 'Core ideas', 'sec_ideas_sub': 'the contributions, and why they work',
  'sec_mech': 'How it works', 'sec_mech_sub': 'the mechanism, concretely',
  'sec_evidence': 'What the paper showed', 'sec_evidence_sub': 'measurements and proofs',
  'sec_limits': 'Limits and trade-offs', 'sec_limits_sub': 'conceded and discovered',
  'sec_legacy': 'What it became', 'sec_legacy_sub': 'the systems that inherited it',
  'sec_quotes': 'In the paper’s words', 'sec_quotes_sub': 'verbatim',
  'sec_terms': 'Vocabulary', 'sec_terms_sub': 'as this paper uses it',
  'sec_timeline': 'On the timeline', 'sec_timeline_sub': 'where this sits in the story',
  'tl_year': 'Year', 'tl_milestone': 'Milestone', 'tl_problem': 'Problem solved',
  'tl_solution': 'How it solved it', 'tl_impact': 'Why it mattered', 'tl_ddia': 'DDIA',
  'view_timeline': 'View on the timeline',
  'toc': 'On this page', 'elsewhere': 'Elsewhere',
  'prev': 'Previous paper', 'next': 'Next paper',
  'foot': 'Distilled from the original papers for <strong>Data System School</strong>. Every page was written after reading the source PDF end to end; the linked PDF is always the authority. Companion to the <a href="{tl}">Data Systems Development Timeline</a>.',
  'foot2': 'MIT licensed. Paper text and figures remain the copyright of their original authors and publishers.',
  'papers_in': 'papers',
 },
 'zh': {
  'lang_attr': 'zh-Hant', 'site': '資料系統經典論文精煉',
  'site_short': '論文精煉',
  'tagline': '把資料系統時間軸上每一篇奠基性論文完整讀過，再濃縮成一頁你真的讀得完的重點。',
  'meta_desc': '{n} 篇資料系統奠基論文的精煉導讀——關聯式模型、B-tree、ARIES、Paxos、MapReduce、Spanner、Raft、Snowflake、Lakehouse 等，每一篇都直接讀原始 PDF 後整理。',
  'kicker_index': 'Data System School · 論文精煉',
  'h1': '經典論文，精煉版',
  'stat_papers': '論文', 'stat_eras': '年代', 'stat_cats': '分類', 'stat_langs': '語言',
  'search_ph': '搜尋論文、作者、概念⋯',
  'all_eras': '所有年代', 'all_cats': '所有分類', 'reset': '重設',
  'timeline_btn': '時間軸', 'school_btn': 'Data System School', 'read': '閱讀',
  'no_results': '沒有符合條件的論文。',
  'skip': '跳至主要內容',
  'crumb_home': '論文精煉',
  'kicker_paper': '論文精煉',
  'read_original': '閱讀原始論文 PDF',
  'back_to_index': '所有論文',
  'authors': '作者', 'venue': '發表於', 'year': '年份', 'source': '來源',
  'sec_tldr': '一口氣講完', 'sec_tldr_sub': '整篇論文的濃縮',
  'sec_context': '在這篇論文之前', 'sec_context_sub': '它所降落的世界',
  'sec_problem': '問題', 'sec_problem_sub': '當時真正壞掉的地方',
  'sec_ideas': '核心概念', 'sec_ideas_sub': '主要貢獻，以及它們為何成立',
  'sec_mech': '運作方式', 'sec_mech_sub': '具體的機制',
  'sec_evidence': '論文證明了什麼', 'sec_evidence_sub': '量測數據與證明',
  'sec_limits': '限制與取捨', 'sec_limits_sub': '論文自承的，以及後來被發現的',
  'sec_legacy': '它後來變成什麼', 'sec_legacy_sub': '繼承這個想法的系統',
  'sec_quotes': '論文原文', 'sec_quotes_sub': '逐字引用',
  'sec_terms': '術語', 'sec_terms_sub': '依本篇論文的用法',
  'sec_timeline': '在時間軸上的位置', 'sec_timeline_sub': '這篇論文在整段故事中的座標',
  'tl_year': '年份', 'tl_milestone': '里程碑', 'tl_problem': '解決的問題',
  'tl_solution': '解決方式', 'tl_impact': '重要性', 'tl_ddia': 'DDIA',
  'view_timeline': '在時間軸上查看',
  'toc': '本頁內容', 'elsewhere': '其他連結',
  'prev': '上一篇', 'next': '下一篇',
  'foot': '為 <strong>Data System School</strong> 精煉自原始論文。每一頁都是完整讀過原始 PDF 之後才動筆；有疑義時，一律以連結的 PDF 原文為準。與<a href="{tl}">資料系統發展時間軸</a>互為姊妹站。',
  'foot2': '本站以 MIT 授權釋出。論文內文與圖表之著作權仍屬原作者及出版單位所有。',
  'papers_in': '篇',
 },
}

FONTS = ('<link rel="preconnect" href="https://fonts.googleapis.com" />\n'
         '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />\n'
         '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?'
         'family=JetBrains+Mono:wght@400;700&family=Space+Grotesk:wght@400;500;700&display=swap" />')


def head(lang, title, desc, css_rel, icon_rel, canon, alt_en, alt_zh):
    t = T[lang]
    return f'''<!DOCTYPE html>
<html lang="{t['lang_attr']}">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<meta name="description" content="{e(desc)}" />
<meta property="og:title" content="{e(title)}" />
<meta property="og:description" content="{e(desc)}" />
<meta property="og:type" content="article" />
<meta property="og:url" content="{e(canon)}" />
<meta name="twitter:card" content="summary" />
<meta name="twitter:title" content="{e(title)}" />
<meta name="twitter:description" content="{e(desc)}" />
<link rel="icon" type="image/svg+xml" href="{icon_rel}" />
{FONTS}
<link rel="stylesheet" href="{css_rel}" />
<title>{e(title)}</title>
<link rel="canonical" href="{e(canon)}" />
<link rel="alternate" hreflang="en" href="{e(alt_en)}" />
<link rel="alternate" hreflang="zh-Hant" href="{e(alt_zh)}" />
<link rel="alternate" hreflang="x-default" href="{e(alt_en)}" />
</head>
<body>
<a href="#main" class="skip-nav">{e(t['skip'])}</a>
'''


def footer(lang, tl_href):
    t = T[lang]
    return f'''<footer class="footer">
    <div class="wrapper">
        <p>{t['foot'].format(tl=e(tl_href))}</p>
        <p>{t['foot2']}</p>
    </div>
</footer>
'''


def lang_switch(lang, href_en, href_zh):
    return f'''<div class="lang-switch">
                <span class="globe" aria-hidden="true">🌐</span>
                <select id="langSelect" class="select lang-select" aria-label="Language / 語言"
                        data-en="{e(href_en)}" data-zh="{e(href_zh)}">
                    <option value="en"{' selected' if lang=='en' else ''}>English</option>
                    <option value="zh"{' selected' if lang=='zh' else ''}>繁體中文</option>
                </select>
            </div>'''


LANG_JS = '''
// The URL decides the language — nothing redirects on load, so a shared link
// always opens in the language it points at. Switching also records the choice
// under 'dss_lang', the key the Data System School landing page reads.
(function () {
    var sel = document.getElementById('langSelect');
    if (!sel) return;
    var isZh = document.documentElement.lang.indexOf('zh') === 0;
    sel.addEventListener('change', function () {
        var wantsZh = sel.value === 'zh';
        try { localStorage.setItem('dss_lang', wantsZh ? 'zh-TW' : 'en'); } catch (err) {}
        if (wantsZh !== isZh) {
            location.href = sel.dataset[wantsZh ? 'zh' : 'en'] + location.search + location.hash;
        }
    });
})();
'''


# ---------------------------------------------------------------- paper page
SECTIONS = [
    ('tldr',     'sec_tldr'),
    ('context',  'sec_context'),
    ('problem',  'sec_problem'),
    ('ideas',    'sec_ideas'),
    ('mechanics','sec_mech'),
    ('evidence', 'sec_evidence'),
    ('limits',   'sec_limits'),
    ('legacy',   'sec_legacy'),
    ('quotes',   'sec_quotes'),
    ('terms',    'sec_terms'),
    ('timeline', 'sec_timeline'),
]


def sec_open(t, key, anchor):
    sub = t.get(key + '_sub', '')
    return (f'<section class="sec" id="{anchor}">\n'
            f'    <h2>{e(t[key])}{f" <em>— {e(sub)}</em>" if sub else ""}</h2>\n')


def paper_page(lang, rec, d, prev, nxt):
    t = T[lang]
    p = d[lang]
    ms = rec['milestone'] if lang == 'en' else rec['milestoneZh']
    slug = rec['slug']
    tl_href = TIMELINE[lang]
    css = '../styles.css' if lang == 'en' else '../../styles.css'
    icon = '../favicon.svg' if lang == 'en' else '../../favicon.svg'
    idx_href = '../index.html' if lang == 'en' else '../index.html'
    canon = f'{BASE}/papers/{slug}.html' if lang == 'en' else f'{BASE}/zh/papers/{slug}.html'
    alt_en = f'{BASE}/papers/{slug}.html'
    alt_zh = f'{BASE}/zh/papers/{slug}.html'
    href_en = f'{BASE}/papers/{slug}.html'
    href_zh = f'{BASE}/zh/papers/{slug}.html'

    title = f"{p['title']} — {t['site_short']}"
    desc = p['oneLiner']

    h = [head(lang, title, desc, css, icon, canon, alt_en, alt_zh)]

    # ---- crumbs + hero
    h.append(f'''<div class="wrapper">
    <nav class="crumbs" aria-label="breadcrumb">
        <a href="{idx_href}">{e(t['crumb_home'])}</a>
        <span class="sep">/</span>
        <a href="{idx_href}#era-{ERAS.index(ms['era'])}">{e(ms['era'])}</a>
        <span class="sep">/</span>
        <span>{e(ms['title'])}</span>
    </nav>
</div>

<header class="paper-hero">
    <div class="wrapper">
        <span class="kicker">{e(t['kicker_paper'])} · {e(rec['milestone']['category'])}</span>
        <h1>{e(p['title'])}</h1>
        <p class="one-liner">{e(p['oneLiner'])}</p>
        <div class="paper-facts">
            <span class="fact"><b>{e(t['authors'])}</b><span>{e(p['authors'])}</span></span>
            <span class="fact"><b>{e(t['venue'])}</b><span>{e(p['venue'])}</span></span>
            <span class="fact"><b>{e(t['year'])}</b><span>{e(ms['year'])}</span></span>
        </div>
        <div class="paper-facts" style="margin-top:12px">
            <a class="btn btn-primary" href="{e(rec['source'])}" target="_blank" rel="noopener noreferrer">{e(t['read_original'])}</a>
            <a class="btn" href="{idx_href}">{e(t['back_to_index'])}</a>
            {lang_switch(lang, href_en, href_zh)}
        </div>
    </div>
</header>

<main id="main" class="wrapper">
<div class="paper-layout">
<div class="paper-body">
''')

    # ---- TL;DR
    h.append(sec_open(t, 'sec_tldr', 'tldr'))
    h.append(f'    <div class="panel panel-tint-blue"><p class="lead">{e(p["tldr"])}</p></div>\n</section>\n\n')

    # ---- context
    h.append(sec_open(t, 'sec_context', 'context'))
    h.append(f'    <div class="panel panel-tint-neutral"><p>{e(p["context"])}</p></div>\n</section>\n\n')

    # ---- problem
    h.append(sec_open(t, 'sec_problem', 'problem'))
    h.append('    <div class="panel panel-tint-red">\n        <ul class="tick t-red">\n')
    for it in p['problem']:
        h.append(f'            <li><span>{e(it)}</span></li>\n')
    h.append('        </ul>\n    </div>\n</section>\n\n')

    # ---- ideas
    h.append(sec_open(t, 'sec_ideas', 'ideas'))
    h.append('    <div class="blocks">\n')
    for i, it in enumerate(p['ideas'], 1):
        h.append(f'''        <article class="block">
            <span class="n" aria-hidden="true">{i:02d}</span>
            <div><h3>{e(it['name'])}</h3><p>{e(it['body'])}</p></div>
        </article>\n''')
    h.append('    </div>\n</section>\n\n')

    # ---- mechanics
    h.append(sec_open(t, 'sec_mech', 'mechanics'))
    h.append('    <div class="blocks blocks-mech">\n')
    for i, it in enumerate(p['mechanics'], 1):
        h.append(f'''        <article class="block">
            <span class="n" aria-hidden="true">{i:02d}</span>
            <div><h3>{e(it['h'])}</h3><p>{e(it['body'])}</p></div>
        </article>\n''')
    h.append('    </div>\n</section>\n\n')

    # ---- evidence
    h.append(sec_open(t, 'sec_evidence', 'evidence'))
    h.append('    <div class="panel panel-tint-green">\n        <ul class="tick t-green">\n')
    for it in p['evidence']:
        h.append(f'            <li><span>{e(it)}</span></li>\n')
    h.append('        </ul>\n    </div>\n</section>\n\n')

    # ---- limits
    h.append(sec_open(t, 'sec_limits', 'limits'))
    h.append('    <div class="panel panel-tint-yellow">\n        <ul class="tick t-yellow">\n')
    for it in p['limits']:
        h.append(f'            <li><span>{e(it)}</span></li>\n')
    h.append('        </ul>\n    </div>\n</section>\n\n')

    # ---- legacy
    h.append(sec_open(t, 'sec_legacy', 'legacy'))
    h.append(f'    <div class="panel panel-tint-blue"><p class="lead">{e(p["legacy"])}</p></div>\n</section>\n\n')

    # ---- quotes
    if p.get('quotes'):
        h.append(sec_open(t, 'sec_quotes', 'quotes'))
        for q in p['quotes']:
            h.append(f'''    <blockquote class="quote">
        <p>“{e(q['q'])}”</p>
        <footer>{e(q['cite'])}</footer>
    </blockquote>\n''')
        h.append('</section>\n\n')

    # ---- terms
    h.append(sec_open(t, 'sec_terms', 'terms'))
    h.append('    <dl class="terms">\n')
    for it in p['terms']:
        h.append(f'        <div class="term"><dt>{e(it["t"])}</dt><dd>{e(it["d"])}</dd></div>\n')
    h.append('    </dl>\n</section>\n\n')

    # ---- timeline linkage
    h.append(sec_open(t, 'sec_timeline', 'timeline'))
    h.append('    <div class="panel">\n        <div class="tl-link">\n')
    rows = [(t['tl_year'], ms['year']), (t['tl_milestone'], ms['title']),
            (t['tl_problem'], ms['problem']), (t['tl_solution'], ms['solution']),
            (t['tl_impact'], ms['impact'])]
    for k, v in rows:
        if v:
            h.append(f'            <div class="tl-row"><b>{e(k)}</b><span>{e(v)}</span></div>\n')
    if ms.get('ddia'):
        chips = ' '.join(f'<span class="badge badge-quiet">{e(c["ch"])}</span>' for c in ms['ddia'])
        h.append(f'            <div class="tl-row"><b>{e(t["tl_ddia"])}</b><span>{chips}</span></div>\n')
    h.append(f'''        </div>
        <p style="margin-top:16px"><a class="ext" href="{e(tl_href)}" target="_blank" rel="noopener noreferrer">{e(t['view_timeline'])}</a></p>
    </div>
</section>

<nav class="pager" aria-label="{e(t['prev'])} / {e(t['next'])}">
''')
    if prev:
        h.append(f'    <a class="prev" href="{prev["slug"]}.html"><b>← {e(t["prev"])}</b><span>{e(prev["title"])}</span></a>\n')
    else:
        h.append('    <div class="spacer"></div>\n')
    if nxt:
        h.append(f'    <a class="next" href="{nxt["slug"]}.html"><b>{e(t["next"])} →</b><span>{e(nxt["title"])}</span></a>\n')
    else:
        h.append('    <div class="spacer"></div>\n')
    h.append('</nav>\n</div>\n\n')

    # ---- sidebar
    toc = []
    for anchor, key in SECTIONS:
        if anchor == 'quotes' and not p.get('quotes'):
            continue
        toc.append(f'            <li><a href="#{anchor}">{e(t[key])}</a></li>')
    h.append(f'''<aside class="paper-aside">
    <div class="side-panel">
        <h2>{e(t['toc'])}</h2>
        <ul class="toc">
{chr(10).join(toc)}
        </ul>
    </div>
    <div class="side-panel">
        <h2>{e(t['elsewhere'])}</h2>
        <div class="side-links">
            <a class="ext" href="{e(rec['source'])}" target="_blank" rel="noopener noreferrer">{e(t['read_original'])}</a>
            <a class="ext" href="{e(tl_href)}" target="_blank" rel="noopener noreferrer">{e(t['timeline_btn'])}</a>
            <a class="ext" href="{SCHOOL}" target="_blank" rel="noopener noreferrer">{e(t['school_btn'])}</a>
        </div>
    </div>
</aside>
</div>
</main>

''')
    h.append(footer(lang, tl_href))
    h.append(f'''<script>{LANG_JS}
// Scrollspy: highlight the section currently in view in the sidebar TOC.
(function () {{
    var links = Array.prototype.slice.call(document.querySelectorAll('.toc a'));
    if (!links.length || !('IntersectionObserver' in window)) return;
    var byId = {{}};
    links.forEach(function (a) {{ byId[a.getAttribute('href').slice(1)] = a; }});
    var seen = new Set();
    var io = new IntersectionObserver(function (entries) {{
        entries.forEach(function (en) {{
            if (en.isIntersecting) seen.add(en.target.id); else seen.delete(en.target.id);
        }});
        var first = links.find(function (a) {{ return seen.has(a.getAttribute('href').slice(1)); }});
        links.forEach(function (a) {{ a.classList.toggle('active', a === first); }});
    }}, {{ rootMargin: '-10% 0px -70% 0px' }});
    Object.keys(byId).forEach(function (id) {{
        var el = document.getElementById(id);
        if (el) io.observe(el);
    }});
}})();
</script>
</body>
</html>
''')
    return ''.join(h)


# ---------------------------------------------------------------- index page
def index_page(lang, items):
    t = T[lang]
    css = 'styles.css' if lang == 'en' else '../styles.css'
    icon = 'favicon.svg' if lang == 'en' else '../favicon.svg'
    papers_dir = 'papers/' if lang == 'en' else 'papers/'
    canon = f'{BASE}/' if lang == 'en' else f'{BASE}/zh/index.html'
    tl_href = TIMELINE[lang]
    n = len(items)
    cats = sorted({it['rec']['milestone']['category'] for it in items})
    desc = t['meta_desc'].format(n=n)
    title = f"{t['site']}"

    h = [head(lang, title, desc, css, icon, canon, f'{BASE}/', f'{BASE}/zh/index.html')]
    h.append(f'''<header class="hero">
    <div class="wrapper">
        <span class="kicker">{e(t['kicker_index'])}</span>
        <h1>{e(t['h1'])}</h1>
        <p class="subtitle">{e(t['tagline'])}</p>
        <div class="stats">
            <div class="stat"><strong>{n}</strong><span>{e(t['stat_papers'])}</span></div>
            <div class="stat"><strong>{len(ERAS)}</strong><span>{e(t['stat_eras'])}</span></div>
            <div class="stat"><strong>{len(cats)}</strong><span>{e(t['stat_cats'])}</span></div>
            <div class="stat"><strong>2</strong><span>{e(t['stat_langs'])}</span></div>
        </div>
    </div>
</header>

<div class="controls-wrap">
    <div class="wrapper">
        <div class="controls">
            <input id="q" class="search" type="search" placeholder="{e(t['search_ph'])}" aria-label="{e(t['search_ph'])}" />
            <select id="eraSel" class="select" aria-label="{e(t['all_eras'])}">
                <option value="all">{e(t['all_eras'])}</option>
''')
    for era in ERAS:
        h.append(f'                <option value="{e(era)}">{e(era)} · {e(ERA_LABEL[lang][era])}</option>\n')
    h.append(f'''            </select>
            <select id="catSel" class="select" aria-label="{e(t['all_cats'])}">
                <option value="all">{e(t['all_cats'])}</option>
''')
    for c in cats:
        h.append(f'                <option value="{e(c)}">{e(c)}</option>\n')
    h.append(f'''            </select>
            <button id="reset" class="btn" type="button">{e(t['reset'])}</button>
        </div>
        <div class="chips">
            <a class="btn" href="{e(tl_href)}" target="_blank" rel="noopener noreferrer">{e(t['timeline_btn'])}</a>
            <a class="btn" href="{SCHOOL}" target="_blank" rel="noopener noreferrer">{e(t['school_btn'])}</a>
            {lang_switch(lang, f'{BASE}/', f'{BASE}/zh/index.html')}
        </div>
    </div>
</div>

<main id="main" class="wrapper">
''')

    for ei, era in enumerate(ERAS):
        group = [it for it in items if it['rec']['milestone']['era'] == era]
        if not group:
            continue
        h.append(f'''<section class="era-section" data-era-section="{e(era)}" id="era-{ei}">
    <div class="era-heading">
        <span>{e(era)} · {e(ERA_LABEL[lang][era])}</span>
        <strong>{len(group)} {e(t['papers_in'])}</strong>
    </div>
    <div class="paper-grid">
''')
        for it in group:
            rec, d = it['rec'], it['d']
            p = d[lang]
            ms = rec['milestone'] if lang == 'en' else rec['milestoneZh']
            hay = ' '.join([p['title'], p['authors'], p['venue'], p['oneLiner'], p['tldr'],
                            ms['title'], rec['milestone']['category'], era,
                            ' '.join(x['name'] for x in p['ideas']),
                            ' '.join(x['t'] for x in p['terms'])]).lower()
            h.append(f'''        <a class="paper-card" href="{papers_dir}{rec['slug']}.html"
           data-era="{e(era)}" data-category="{e(rec['milestone']['category'])}"
           data-search="{e(hay)}">
            <div class="pc-head">
                <div>
                    <span class="pc-year">{e(ms['year'])}</span>
                    <h3>{e(p['title'])}</h3>
                </div>
                <span class="badge">{e(rec['milestone']['category'])}</span>
            </div>
            <div class="pc-authors">{e(p['authors'])}</div>
            <p class="pc-line">{e(p['oneLiner'])}</p>
            <div class="pc-foot">
                <span class="pc-venue">{e(p['venue'])}</span>
                <span class="pc-go">{e(t['read'])} →</span>
            </div>
        </a>
''')
        h.append('    </div>\n</section>\n\n')

    h.append(f'''<div id="noResults" class="no-results">{e(t['no_results'])}</div>
</main>

''')
    h.append(footer(lang, tl_href))
    h.append(f'''<script>{LANG_JS}
// Filtering: free-text search plus era and category selects, all ANDed.
// Era sections hide themselves once every card inside them is filtered out.
(function () {{
    var q = document.getElementById('q');
    var eraSel = document.getElementById('eraSel');
    var catSel = document.getElementById('catSel');
    var reset = document.getElementById('reset');
    var cards = Array.prototype.slice.call(document.querySelectorAll('.paper-card'));
    var sections = Array.prototype.slice.call(document.querySelectorAll('.era-section'));
    var noResults = document.getElementById('noResults');

    function apply() {{
        var term = q.value.trim().toLowerCase();
        var era = eraSel.value, cat = catSel.value, shown = 0;
        cards.forEach(function (c) {{
            var ok = (era === 'all' || c.dataset.era === era)
                  && (cat === 'all' || c.dataset.category === cat)
                  && (!term || c.dataset.search.indexOf(term) !== -1);
            c.style.display = ok ? '' : 'none';
            if (ok) shown++;
        }});
        sections.forEach(function (s) {{
            var any = s.querySelectorAll('.paper-card:not([style*="display: none"])').length;
            s.style.display = any ? '' : 'none';
        }});
        noResults.style.display = shown ? 'none' : 'block';
        var p = new URLSearchParams();
        if (term) p.set('q', q.value.trim());
        if (era !== 'all') p.set('era', era);
        if (cat !== 'all') p.set('cat', cat);
        var s = p.toString();
        history.replaceState(null, '', s ? '?' + s : location.pathname);
    }}

    // Deep links: ?q=…&era=…&cat=… restores a filtered view.
    var params = new URLSearchParams(location.search);
    if (params.get('q')) q.value = params.get('q');
    if (params.get('era')) eraSel.value = params.get('era');
    if (params.get('cat')) catSel.value = params.get('cat');

    q.addEventListener('input', apply);
    eraSel.addEventListener('change', apply);
    catSel.addEventListener('change', apply);
    reset.addEventListener('click', function () {{
        q.value = ''; eraSel.value = 'all'; catSel.value = 'all'; apply();
    }});
    apply();
}})();
</script>
</body>
</html>
''')
    return ''.join(h)


def main():
    reg = json.load(open(HERE / 'registry.json'))
    items, missing = [], []
    for rec in reg:
        f = HERE / 'papers' / f"{rec['slug']}.json"
        if not f.exists():
            missing.append(rec['slug']); continue
        items.append({'rec': rec, 'd': json.load(open(f))})
    if missing:
        print('MISSING:', ', '.join(missing), file=sys.stderr)

    # Era order first, then registry (chronological) order within an era.
    items.sort(key=lambda it: (ERAS.index(it['rec']['milestone']['era']), it['rec']['tlIndex']))

    (OUT / 'papers').mkdir(parents=True, exist_ok=True)
    (OUT / 'zh' / 'papers').mkdir(parents=True, exist_ok=True)

    for lang in ('en', 'zh'):
        sub = OUT / 'papers' if lang == 'en' else OUT / 'zh' / 'papers'
        for i, it in enumerate(items):
            prev = ({'slug': items[i-1]['rec']['slug'], 'title': items[i-1]['d'][lang]['title']}
                    if i else None)
            nxt = ({'slug': items[i+1]['rec']['slug'], 'title': items[i+1]['d'][lang]['title']}
                   if i + 1 < len(items) else None)
            (sub / f"{it['rec']['slug']}.html").write_text(
                paper_page(lang, it['rec'], it['d'], prev, nxt), encoding='utf-8')
        target = OUT / 'index.html' if lang == 'en' else OUT / 'zh' / 'index.html'
        target.write_text(index_page(lang, items), encoding='utf-8')

    # sitemap — both catalogues plus every paper in both languages
    urls = [f'{BASE}/', f'{BASE}/zh/index.html']
    for it in items:
        s = it['rec']['slug']
        urls += [f'{BASE}/papers/{s}.html', f'{BASE}/zh/papers/{s}.html']
    sm = ['<?xml version="1.0" encoding="UTF-8"?>',
          '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for u in urls:
        sm.append(f'  <url><loc>{e(u)}</loc></url>')
    sm.append('</urlset>')
    (OUT / 'sitemap.xml').write_text('\n'.join(sm) + '\n', encoding='utf-8')

    print(f'built {len(items)} papers x 2 languages ({len(items)*2 + 2} files) + sitemap')
    return len(missing)


if __name__ == '__main__':
    sys.exit(1 if main() else 0)
