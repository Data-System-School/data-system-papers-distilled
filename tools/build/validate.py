#!/usr/bin/env python3
"""Validate the distilled JSON files against the brief's schema."""
import json, glob, os, re, sys, pathlib

HERE = pathlib.Path(__file__).resolve().parent
STR_KEYS  = ['title', 'authors', 'venue', 'oneLiner', 'tldr', 'context', 'legacy']
LIST_STR  = ['problem', 'evidence', 'limits']
LIST_OBJ  = {'ideas': ('name', 'body'), 'mechanics': ('h', 'body'),
             'terms': ('t', 'd'), 'quotes': ('q', 'cite')}
RANGE     = {'problem': (4, 6), 'evidence': (4, 6), 'limits': (3, 5),
             'ideas': (4, 7), 'mechanics': (4, 7), 'terms': (6, 9), 'quotes': (1, 3)}
# Simplified-only characters — each of these has a distinct traditional form,
# so a single hit means the zh side slipped into Simplified somewhere.
_SIMP = ('数据库优网络设将实现结构连续给两为这样对应从时间过让录杂输个业级门经验层单纯质题'
         '传还满开关闭发处产资销营运软则义变标态选择项针检询证据类顺终执备储转载权边势简复'
         '说论认识语读写环该键节组图显编码压缩缓线锁队请务调价历汇总归纳带执异质')
SIMPLIFIED = re.compile('[' + _SIMP + ']')

bad = 0
files = sorted(glob.glob(str(HERE / 'papers' / '*.json')))
for f in files:
    slug = os.path.basename(f)[:-5]
    errs = []
    try:
        d = json.load(open(f, encoding='utf-8'))
    except Exception as ex:
        print(f'✗ {slug}: unparseable — {ex}'); bad += 1; continue

    for lang in ('en', 'zh'):
        if lang not in d:
            errs.append(f'missing "{lang}"'); continue
        p = d[lang]
        for k in STR_KEYS:
            if not isinstance(p.get(k), str) or not p[k].strip():
                errs.append(f'{lang}.{k} empty/not a string')
        for k in LIST_STR:
            v = p.get(k)
            if not isinstance(v, list) or not all(isinstance(x, str) and x.strip() for x in v):
                errs.append(f'{lang}.{k} not a list of non-empty strings'); continue
            lo, hi = RANGE[k]
            if not lo <= len(v) <= hi: errs.append(f'{lang}.{k} len={len(v)} (want {lo}-{hi})')
        for k, keys in LIST_OBJ.items():
            v = p.get(k)
            if not isinstance(v, list) or not all(isinstance(x, dict) and all(x.get(kk) for kk in keys) for x in v):
                errs.append(f'{lang}.{k} malformed'); continue
            lo, hi = RANGE[k]
            if not lo <= len(v) <= hi: errs.append(f'{lang}.{k} len={len(v)} (want {lo}-{hi})')
        # No markup leaking into the page.
        blob = json.dumps(p, ensure_ascii=False)
        for pat, why in [(r'<[a-zA-Z/][^>]{0,40}>', 'HTML tag'), (r'\*\*', 'markdown bold'),
                         (r'`', 'backtick')]:
            if re.search(pat, blob): errs.append(f'{lang} contains {why}')

    # Parallel structure: en and zh must line up element for element.
    if 'en' in d and 'zh' in d:
        for k in LIST_STR + list(LIST_OBJ):
            a, b = d['en'].get(k), d['zh'].get(k)
            if isinstance(a, list) and isinstance(b, list) and len(a) != len(b):
                errs.append(f'{k}: en={len(a)} vs zh={len(b)}')
        zh_blob = json.dumps(d['zh'], ensure_ascii=False)
        hits = sorted(set(SIMPLIFIED.findall(zh_blob)))
        if hits: errs.append('simplified chars in zh: ' + ' '.join(hits))
        if not re.search(r'[一-鿿]', zh_blob): errs.append('zh has no Chinese text')

    if errs:
        bad += 1
        print(f'✗ {slug}')
        for x in errs: print(f'    {x}')
    else:
        print(f'✓ {slug}')

print(f'\n{len(files)} files, {bad} with problems')
sys.exit(1 if bad else 0)
