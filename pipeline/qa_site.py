#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Static QA for the generated site: broken internal links, missing assets, placeholders, attribute glitches."""
import os, re, sys, glob, html, collections
from urllib.parse import unquote, urlsplit

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(ROOT, 'site')
problems = collections.defaultdict(list)

files = [f for f in glob.glob(os.path.join(SITE, '**', '*'), recursive=True) if os.path.isfile(f)]
html_files = [f for f in files if f.endswith('.html')]
print('html files:', len(html_files), '| total files:', len(files))

ids_cache = {}
def ids_of(path):
    if path not in ids_cache:
        h = open(path, encoding='utf-8', errors='ignore').read()
        ids_cache[path] = set(re.findall(r'\bid="([^"]+)"', h))
    return ids_cache[path]

n_links = 0
for f in html_files:
    h = open(f, encoding='utf-8', errors='ignore').read()
    rel = os.path.relpath(f, SITE)
    # links & assets
    for m in re.finditer(r'\b(href|src)="([^"]*)"', h):
        attr, url = m.group(1), html.unescape(m.group(2))
        if not url or url.startswith(('http://', 'https://', 'mailto:', 'data:', 'javascript:', '#')):
            if url.startswith('#') and len(url) > 1:
                if url[1:] not in ids_of(f): problems['broken_fragment'].append(f'{rel} -> {url}')
            continue
        n_links += 1
        sp = urlsplit(url)
        path = unquote(sp.path)
        target = os.path.normpath(os.path.join(os.path.dirname(f), path))
        if not os.path.exists(target):
            if rel != '404.html': problems['missing_target'].append(f'{rel} -> {url}')
        elif sp.fragment and target.endswith('.html'):
            if sp.fragment not in ids_of(target):
                problems['broken_fragment'].append(f'{rel} -> {url}')
    # placeholders / artefacts
    if 'placeholder' in h.lower() and '尚在撰写' in h: problems['placeholder_page'].append(rel)
    if '&lt;span class=' in h or '<span class="lang-zh">' in re.sub(r'<span class="lang-(zh|en)">.*?</span>', '', h, flags=re.S) and False:
        pass
    for m in re.finditer(r'(placeholder|aria-label|data-ph-zh|data-ph-en)="([^"]*)"', h):
        if '<span' in m.group(2) or "'" in m.group(2)[:1]: problems['bad_attr'].append(f'{rel} {m.group(1)}={m.group(2)[:60]}')
    # unrendered markdown italics/bold in editorial spans
    for m in re.finditer(r'<p>([^<]*(\*[^*]{1,60}\*)[^<]*)</p>', h):
        problems['raw_asterisk'].append(f'{rel}: {m.group(1)[:80]}')
    # leftover [n] citations in editorial (Chinese/English) paragraphs
    for cls in ('prose lang-en', 'prose lang-zh'):
        for m in re.finditer(rf'<div class="{cls}">(.*?)</div>', h, flags=re.S):
            txt = re.sub(r'<a class="cite".*?</a>', '', m.group(1))
            txt = re.sub(r'<[^>]+>', '', txt)
            if re.search(r'\[\d+\]', txt): problems['raw_citation_in_editorial'].append(f'{rel}: {re.search(r".{0,30}\[\d+\].{0,30}", txt).group(0)}')
    # empty editorial (non-placeholder)
    if rel.startswith('c/') and 'id="bg"' not in h and '尚在撰写' not in h:
        problems['missing_bg_section'].append(rel)
    if rel.startswith('c/') and 'id="va"' not in h and '尚在撰写' not in h:
        problems['missing_va_section'].append(rel)

# css url() checks
for f in glob.glob(os.path.join(SITE, 'assets', '**', '*.css'), recursive=True):
    css = open(f, encoding='utf-8', errors='ignore').read()
    for m in re.finditer(r"url\(['\"]?([^'\")]+)['\"]?\)", css):
        u = m.group(1)
        if u.startswith('data:'): continue
        t = os.path.normpath(os.path.join(os.path.dirname(f), u))
        if not os.path.exists(t): problems['missing_css_asset'].append(f'{os.path.relpath(f, SITE)} -> {u}')

print('checked links:', n_links)
for k, v in problems.items():
    print(f'\n== {k}: {len(v)}')
    for x in v[:12]: print('   ', x)
if not problems: print('NO PROBLEMS FOUND')
sys.exit(1 if any(k in problems for k in ('missing_target', 'broken_fragment', 'missing_css_asset', 'placeholder_page', 'missing_bg_section', 'missing_va_section', 'bad_attr')) else 0)
