#!/usr/bin/env python3
"""Add the "star this repo on GitHub" ask to the header and footer of every page.

Why this is a post-processor and not part of tools/build/generate.py: for the
same reason tools/seo_enrich.py is one — the pages on disk have drifted ahead of
that generator (the mobile TOC toggle and the ?era= breadcrumb params exist only
in the published HTML), so running generate.py today would delete them. The
published files are the real source of truth, so this script edits them, and
every block it writes is fenced by markers and stripped before being rewritten.
That makes it *idempotent*: run it as many times as you like, including right
after someone resyncs and re-runs the generator.

The ask is deliberately a plain <a> with no star count. A live count would mean
an api.github.com fetch on every page load, and the unauthenticated API is
rate-limited per IP — the number would render blank exactly when the site is
busiest, which is worse than not showing one.

Usage: python3 tools/star_cta.py [--check]
       --check exits 1 if any file would change, and writes nothing.
"""
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).resolve().parent
OUT = HERE.parent
REPO = 'https://github.com/Data-System-School/data-system-papers-distilled'
REPO_NAME = 'data-system-papers-distilled'

START, END = '<!-- star-cta:start -->', '<!-- star-cta:end -->'
CSS_START, CSS_END = '/* star-cta:start */', '/* star-cta:end */'
# tools/seo_enrich.py also owns a fenced block at the tail of styles.css, and it
# rewrites that block to be *last* on every run. If this script also appended,
# the two would trade places forever and each would report the other's output as
# dirty. Parking this block immediately above the seo-enrich fence gives both
# scripts the same fixed point no matter which order they run in.
SEO_CSS_START = '/* seo-enrich:start */'

T = {
    'en': {
        'header': 'Star this repo on GitHub',
        'heading': 'Star this project',
        'body': ('These distillations are free and open source. If they saved you a weekend of '
                 'wrestling with PDFs, star the repo on GitHub — it is the clearest signal that '
                 'the work is worth continuing, and it is how most people find the project in '
                 'the first place.'),
        'button': f'Star {REPO_NAME}',
    },
    'zh': {
        'header': '到 GitHub 給這個專案一顆星',
        'heading': '為這個專案加星',
        'body': ('這些論文精煉完全免費且開源。如果它替你省下了一個週末的 PDF 苦讀，'
                 '請到 GitHub 給這個 repo 一顆星——那是我們判斷這件事值不值得繼續做下去'
                 '最清楚的訊號，也是多數人一開始認識這個專案的途徑。'),
        'button': f'為 {REPO_NAME} 加星',
    },
}

CSS = f'''{CSS_START}
/* GitHub star ask. Borrows the .btn press so it feels like the rest of the
   chrome, tinted yellow so it still reads as a request rather than a filter. */
.star-cta {{
    display: inline-flex; align-items: center; gap: 10px;
    border: 2px solid var(--line); background: var(--tint-yellow); color: var(--ink);
    padding: 11px 16px; text-decoration: none;
    font-family: var(--mono); font-size: 12px; font-weight: 700;
    letter-spacing: .04em; text-transform: uppercase;
    box-shadow: 4px 4px 0 var(--shadow);
    transition: transform .08s ease, box-shadow .08s ease;
}}
.star-cta:hover {{ transform: translate(2px, 2px); box-shadow: 2px 2px 0 var(--shadow); text-decoration: none; }}
.star-cta:active {{ transform: translate(4px, 4px); box-shadow: 0 0 0 var(--shadow); }}
.star-cta:focus-visible {{ outline: 3px solid var(--blue); outline-offset: 3px; }}
.star-cta .star {{ color: var(--red); font-size: 15px; line-height: 1; }}
.hero .star-cta, .paper-hero .star-cta {{ margin-top: 22px; }}
.star-block {{
    margin: 26px 0 0; padding: 20px 22px;
    border: 2px solid var(--line); background: var(--paper);
    box-shadow: 4px 4px 0 var(--shadow);
}}
.star-block h2 {{
    margin: 0 0 9px; font-family: var(--mono); font-size: 11px; font-weight: 700;
    letter-spacing: .08em; text-transform: uppercase; color: var(--muted2);
}}
.star-block p {{ margin: 0 0 16px; max-width: 640px; }}
/* zh-Hant runs long in the button; let it wrap instead of overflowing narrow screens. */
@media (max-width: 560px) {{ .star-cta {{ white-space: normal; }} }}
{CSS_END}'''


def header_block(lang, indent='        '):
    t = T[lang]
    return (f'{indent}{START}\n'
            f'{indent}<a class="star-cta" href="{REPO}" target="_blank" rel="noopener noreferrer">\n'
            f'{indent}    <span class="star" aria-hidden="true">★</span>\n'
            f'{indent}    <span>{t["header"]}</span>\n'
            f'{indent}</a>\n'
            f'{indent}{END}\n')


def footer_block(lang, indent='        '):
    t = T[lang]
    return (f'{indent}{START}\n'
            f'{indent}<section class="star-block" aria-labelledby="star-heading">\n'
            f'{indent}    <h2 id="star-heading">{t["heading"]}</h2>\n'
            f'{indent}    <p>{t["body"]}</p>\n'
            f'{indent}    <a class="star-cta" href="{REPO}" target="_blank" rel="noopener noreferrer">\n'
            f'{indent}        <span class="star" aria-hidden="true">★</span>\n'
            f'{indent}        <span>{t["button"]}</span>\n'
            f'{indent}    </a>\n'
            f'{indent}</section>\n'
            f'{indent}{END}\n')


def strip_blocks(src):
    """Remove anything this script wrote before, so a re-run replaces rather than stacks.

    The pattern swallows the leading indentation and the trailing newline the
    inserters add, so strip is the exact inverse of apply — which is what makes a
    second run a byte-for-byte no-op.
    """
    return re.sub(r'[ \t]*' + re.escape(START) + r'.*?' + re.escape(END) + r'\n',
                  '', src, flags=re.S)


def insert_before_close(src, open_pat, block, label, path):
    """Splice `block` in as the last child of the element `open_pat` opens.

    Both the hero and the footer close with a wrapper </div> then the element's
    own tag, so the anchor is that pair — matched only inside the element's own
    span, which keeps the paper pages' inline <footer> blockquote captions out of
    reach of the footer anchor.
    """
    m = re.search(open_pat, src)
    if not m:
        raise SystemExit(f'{path}: no {label} to anchor to')
    close = re.compile(r'([ \t]*</div>\n</(?:header|footer)>)')
    tail = close.search(src, m.end())
    if not tail:
        raise SystemExit(f'{path}: {label} has no wrapper close to insert before')
    return src[:tail.start()] + block + src[tail.start():]


def apply(path, lang):
    src = strip_blocks(path.read_text(encoding='utf-8'))
    src = insert_before_close(src, r'<header class="(?:hero|paper-hero)">',
                              header_block(lang), 'hero header', path)
    src = insert_before_close(src, r'<footer class="footer">',
                              footer_block(lang), 'site footer', path)
    return src


def write(path, new, check, changed):
    if path.read_text(encoding='utf-8') != new:
        changed.append(path)
        if not check:
            path.write_text(new, encoding='utf-8')


def main():
    check = '--check' in sys.argv
    changed = []
    pages = []
    for lang, root in (('en', OUT), ('zh', OUT / 'zh')):
        pages.append((root / 'index.html', lang))
        pages.extend((p, lang) for p in sorted((root / 'papers').glob('*.html')))

    for path, lang in pages:
        write(path, apply(path, lang), check, changed)

    css_path = OUT / 'styles.css'
    css = re.sub(re.escape(CSS_START) + r'.*?' + re.escape(CSS_END) + r'\n*',
                 '', css_path.read_text(encoding='utf-8'), flags=re.S)
    seo = css.find(SEO_CSS_START)
    if seo == -1:
        new_css = css.rstrip('\n') + '\n\n' + CSS + '\n'
    else:
        # Reproduce seo_enrich's own spacing exactly — one blank line between
        # blocks, one trailing newline — so neither script sees the other's
        # output as a diff.
        new_css = css[:seo].rstrip('\n') + '\n\n' + CSS + '\n\n' + css[seo:].rstrip('\n') + '\n'
    write(css_path, new_css, check, changed)

    if check:
        print(f'{len(changed)} file(s) would change')
        return 1 if changed else 0
    print(f'star CTA applied to {len(pages)} pages + styles.css; '
          f'{len(changed)} file(s) written')
    return 0


if __name__ == '__main__':
    sys.exit(main())
