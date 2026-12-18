#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build the bilingual static site into ./site from _research/mirror + content/*.json.

Usage: python3 pipeline/build_site.py [--allow-missing]
"""
import json, os, re, sys, shutil, html, datetime, collections, urllib.parse
import markdown as mdlib

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'pipeline'))
from strings import SITE, CHAPTERS, CH_BY_ID

MIRROR = os.path.join(ROOT, '_research', 'mirror')
CONTENT = os.path.join(ROOT, 'content')
OUT = os.path.join(ROOT, 'site')
ASSETS = os.path.join(ROOT, 'pipeline', 'assets')
FONTS = os.path.join(ROOT, 'pipeline', 'fonts')

ALLOW_MISSING = '--allow-missing' in sys.argv
SNAPSHOT_DATE = '2026-12-18'
SRC_SITE = 'https://conjectures.claude.com/genome-gazing'
# Canonical URL used for og:url / og:image. Overridable so a mirror on another host
# (e.g. GitLab Pages) can build with its own address; defaults to the GitHub Pages site.
SITE_URL = os.environ.get('SITE_URL', 'https://ww20hust.github.io/genome-gazing-companion/')
if not SITE_URL.endswith('/'):
    SITE_URL += '/'

MD = mdlib.Markdown(extensions=['tables', 'sane_lists'])

# ----------------------------------------------------------------------------- helpers
def esc(s):
    return html.escape(s or '', quote=True)

def inline_md(s):
    """Render small inline markdown (*em*, **strong**) for titles/cards/labels."""
    s = esc(s or '')
    s = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', s)
    s = re.sub(r'\*([A-Za-z][A-Za-z0-9-]+)\*(?=s\b)', r'<em>\1</em>', s)
    s = re.sub(r'(?<![A-Za-z0-9*])\*(?!\s)([^*]+?)(?<!\s)\*(?![A-Za-z0-9*])', r'<em>\1</em>', s)
    return s

def md_plain(s):
    """Markdown -> plain text for attributes."""
    s = re.sub(r'!\[[^\]]*\]\([^)]*\)', ' ', s or '')
    s = re.sub(r'\[([^\]]*)\]\([^)]*\)', r'\1', s)
    s = re.sub(r'[*_`#>]', '', s)
    return re.sub(r'\s+', ' ', s).strip()

def render_md(text, img_base='', cid=None, ref_prefix='ref-', cite=True):
    """Render original-record markdown (with citations, images, tables)."""
    text = text or ''
    # protect images -> placeholders
    figs = []
    def _img(m):
        alt, src = m.group(1), m.group(2)
        name = os.path.basename(src)
        figs.append((alt, name))
        return f'\n\n@@FIG{len(figs)-1}@@\n\n'
    text = re.sub(r'!\[([^\]]*)\]\(([^)]+)\)', _img, text)
    # citations like [1] [1][2] [3,4] [1–3]
    if cite:
        def _cite(m):
            body = m.group(1)
            first = re.split(r'[,–\-]', body)[0].strip()
            return f'<a class="cite" href="#{ref_prefix}{first}" data-ref="{ref_prefix}{first}">{body}</a>'
        text = re.sub(r'\[(\d+(?:\s*[,–\-]\s*\d+)*)\](?!\()', _cite, text)
    MD.reset()
    out = MD.convert(text)
    for i, (alt, name) in enumerate(figs):
        tag = f'<figure class="chart"><img src="{img_base}{esc(name)}" alt="{esc(md_plain(alt))}" loading="lazy"><figcaption>{inline_md(alt)}</figcaption></figure>'
        out = re.sub(rf'<p>\s*@@FIG{i}@@\s*</p>', lambda m: tag, out)
        out = out.replace(f'@@FIG{i}@@', tag)
    return out

def render_editorial(text):
    """Render our own prose: escape HTML, then minimal markdown (paragraphs, *em*, **strong**)."""
    s = html.escape(text or '', quote=False)
    s = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', s)
    s = re.sub(r'\*([A-Za-z][A-Za-z0-9-]+)\*(?=s\b)', r'<em>\1</em>', s)
    s = re.sub(r'(?<![A-Za-z0-9*])\*(?!\s)([^*]+?)(?<!\s)\*(?![A-Za-z0-9*])', r'<em>\1</em>', s)
    parts = [p.strip() for p in re.split(r'\n\s*\n', s) if p.strip()]
    return '\n'.join('<p>' + p.replace('\n', ' ') + '</p>' for p in parts)

# ----------------------------------------------------------------------------- load data
idx = json.load(open(os.path.join(MIRROR, 'index.json')))
col = idx['collections'][0]['body']
cs = idx['conjectures']
by_sec = collections.defaultdict(list)
for c in cs:
    by_sec[c['section']].append(c)
ordered = []
for ch in CHAPTERS:
    ordered.extend(by_sec[ch['id']])
assert len(ordered) == len(cs), (len(ordered), len(cs))

SEP = r'(?<![A-Za-z])'
CJK_RE = re.compile(r'[一-鿿]')

PAGES = {}
SEQ = {}
ITEMS = []
for i, c in enumerate(ordered, 1):
    cid = c['id']
    j = json.load(open(os.path.join(MIRROR, f"c/{cid}/v{c['current_version']}/page.json")))
    PAGES[cid] = j
    SEQ[cid] = i
    ITEMS.append(c)

def load_content(cid):
    p = os.path.join(CONTENT, f'{cid}.json')
    if os.path.exists(p):
        return json.load(open(p, encoding='utf-8'))
    if not ALLOW_MISSING:
        raise SystemExit(f'missing content/{cid}.json — run the editorial pipeline first (or pass --allow-missing)')
    return None

CONT = {}
missing = []
for c in ordered:
    d = load_content(c['id'])
    if d is None:
        missing.append(c['id'])
        # build a minimal placeholder so the site can still be previewed
        b = PAGES[c['id']]['body']
        d = {'id': c['id'], 'title_zh': b['title'], 'card_short_zh': b['card']['short'], 'card_text_zh': b['card']['text'],
             'sig_zh': '', 'background_en': '', 'background_zh': '', 'interpretation_en': '', 'interpretation_zh': '',
             'validation_en': '', 'validation_zh': '', 'pitfalls_en': '', 'pitfalls_zh': '', 'approach': 'both', 'difficulty': 'medium', 'experiments': [], 'placeholder': True}
    CONT[c['id']] = d
if missing:
    print('WARNING: missing editorial content for', len(missing), 'ids:', ','.join(missing))

def state_of(c):
    if c['status'] == 'finding': return 'finding'
    if c.get('is_work_active'): return 'testing'
    return 'conjecture'

def outcome_meta(c):
    """Parse the original 'outcome' block for the status phrase (e.g. 'Being tested by X'), stopping before body prose."""
    j = PAGES[c['id']]
    for b in j['body']['blocks']:
        if b['label'] == 'outcome':
            raw = (b['markdown'] or '').split('\n')[0].strip()
            t = md_plain(raw)
            return t
    return ''

def outcome_short_en(c):
    t = outcome_meta(c)
    m = re.match(r'(Being tested|Experimentally supported)\s*(by\s+[^T]*?)?(\s*Tested by|$)', t)
    return t[:160]

# ----------------------------------------------------------------------------- lang helpers
def t(key, lang):
    return SITE[lang][key]

def both(fn_zh, fn_en):
    """Return two spans for language switching."""
    return f'<span class="lang-zh">{fn_zh}</span><span class="lang-en">{fn_en}</span>'

def ch_of(c):
    return CH_BY_ID[c['section']]

def ch_style(c):
    return f'--ch:var({ch_of(c)["ch"]})'

# ----------------------------------------------------------------------------- assets
def copy_assets():
    a = os.path.join(OUT, 'assets')
    if os.path.exists(a): shutil.rmtree(a)
    os.makedirs(os.path.join(a, 'fonts', 'latin'), exist_ok=True)
    latin = os.path.join(FONTS, 'latin')
    for f in os.listdir(latin):
        if f.endswith('.woff2'):
            shutil.copy2(os.path.join(latin, f), os.path.join(a, 'fonts', 'latin', f))
    for f in ('OFL-Latin.txt', 'OFL-NotoSerifSC.txt', 'OFL-LXGWWenKai.txt'):
        if os.path.exists(os.path.join(FONTS, f)):
            shutil.copy2(os.path.join(FONTS, f), os.path.join(a, 'fonts', f))
    # cjk css generated separately by pipeline/subset_fonts.py
    cjkcss = os.path.join(FONTS, 'cjk.css')
    if os.path.exists(cjkcss):
        shutil.copy2(cjkcss, os.path.join(a, 'fonts', 'cjk.css'))
        for f in os.listdir(os.path.join(FONTS, 'cjk')):
            if f.endswith('.woff2'):
                shutil.copy2(os.path.join(FONTS, 'cjk', f), os.path.join(a, 'fonts', f))
    shutil.copy2(os.path.join(ASSETS, 'site.css'), os.path.join(a, 'site.css'))
    shutil.copy2(os.path.join(ASSETS, 'site.js'), os.path.join(a, 'site.js'))
    # per-conjecture images
    n = 0
    for c in ordered:
        cid = c['id']
        j = PAGES[cid]
        dst = os.path.join(a, 'img', cid)
        os.makedirs(dst, exist_ok=True)
        names = set()
        for f in j.get('files', []):
            nm = os.path.basename(f['name'])
            src = os.path.join(MIRROR, f['path'])
            if os.path.exists(src):
                shutil.copy2(src, os.path.join(dst, nm)); names.add(nm); n += 1
        if c.get('figure'):
            src = os.path.join(MIRROR, c['figure'])
            if os.path.exists(src):
                shutil.copy2(src, os.path.join(dst, 'figure.svg')); n += 1
    return n

# ----------------------------------------------------------------------------- layout
def logo_svg():
    return ('<svg class="mark" viewBox="0 0 32 32" aria-hidden="true"><g fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round">'
            '<path d="M10 3.5c6 4 6 8.5 0 12.5s-6 8.5 0 12.5"/><path d="M22 3.5c-6 4-6 8.5 0 12.5s6 8.5 0 12.5"/></g>'
            '<g stroke="var(--paper-raise)" stroke-width="5.2" stroke-linecap="round" fill="none"><path d="M10 6c4 2.5 8 2.5 12 0"/></g>'
            '<g stroke="currentColor" stroke-width="1.8" stroke-linecap="round" fill="none" opacity=".55"><path d="M10 6c4 2.5 8 2.5 12 0"/></g></svg>')

def ui_json():
    return json.dumps(SITE, ensure_ascii=False)

def header(root, active):
    s = SITE
    nav = [(f'{root}index.html', 'nav_home', 'home'), (f'{root}catalog/index.html', 'nav_catalog', 'catalog'), (f'{root}methods/index.html', 'nav_methods', 'methods'), (f'{root}about/index.html', 'nav_about', 'about')]
    links = ''.join(
        f'<a href="{href}"{" aria-current=\"page\"" if key == active else ""}>'
        f'<span class="lang-zh">{esc(s["zh"][k])}</span><span class="lang-en">{esc(s["en"][k])}</span></a>' for href, k, key in nav)
    brand_name = both(esc(s['zh']['site_name']), 'Genome Gazing')
    brand_sub = both(esc(s['zh']['site_sub']), esc(s['en']['site_sub']))
    return f'''<a class="skip" href="#main">{both("跳到正文", "Skip to content")}</a>
<header class="site-head">
  <div class="inner">
    <a class="brand" href="{root}index.html" aria-label="Genome Gazing — home">
      {logo_svg()}
      <span class="name">{brand_name}<small>{brand_sub}</small></span>
    </a>
    <nav class="nav" aria-label="Primary">{links}</nav>
    <span class="spacer"></span>
    <a class="search-mini" href="{root}catalog/index.html#cat-q"><svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/></svg>{both("搜索猜想", "Search")}<kbd>/</kbd></a>
    <div class="lang-switch" role="group" aria-label="Language">
      <button type="button" data-setlang="zh" aria-pressed="true" lang="zh-CN">中文</button>
      <button type="button" data-setlang="en" aria-pressed="false" lang="en">EN</button>
    </div>
  </div>
</header>'''

def footer(root):
    s = SITE
    cite_text = 'Claude Conjectures. “{title}.” Genome Gazing, Catalog I, Anthropic, 2026. ' + SRC_SITE
    return f'''<footer class="site-foot">
  <div class="inner">
    <div>
      <div class="brandline">{logo_svg()}{both(esc(s["zh"]["site_name"]), esc(s["en"]["site_name"]))}</div>
      <p>{both(esc(s["zh"]["footer_blurb"]), esc(s["en"]["footer_blurb"]))}</p>
    </div>
    <div>
      <h4>{both(esc(s["zh"]["footer_read"]), esc(s["en"]["footer_read"]))}</h4>
      <ul>
        <li><a href="{root}catalog/index.html">{both(esc(s["zh"]["footer_catalog"]), esc(s["en"]["footer_catalog"]))}</a></li>
        <li><a href="{root}catalog/index.html?status=supported">{both(esc(s["zh"]["footer_findings"]), esc(s["en"]["footer_findings"]))}</a></li>
        <li><a href="{root}catalog/index.html?status=testing">{both(esc(s["zh"]["footer_testing"]), esc(s["en"]["footer_testing"]))}</a></li>
        <li><a href="{root}methods/index.html">{both(esc(s["zh"]["footer_methods"]), esc(s["en"]["footer_methods"]))}</a></li>
        <li><a href="{root}about/index.html">{both(esc(s["zh"]["footer_about"]), esc(s["en"]["footer_about"]))}</a></li>
      </ul>
    </div>
    <div>
      <h4>{both(esc(s["zh"]["footer_sources"]), esc(s["en"]["footer_sources"]))}</h4>
      <p>{both(esc(s["zh"]["footer_source"]), esc(s["en"]["footer_source"]))}</p>
      <p>{both(esc(s["zh"]["footer_paper"]), esc(s["en"]["footer_paper"]))}</p>
      <p>{both(esc(s["zh"]["footer_editorial"]), esc(s["en"]["footer_editorial"]))}</p>
      <p style="font-size:.8rem;opacity:.85">{both(esc(s["zh"]["footer_license"]), esc(s["en"]["footer_license"]))}</p>
    </div>
  </div>
  <div class="legal"><div class="inner"><span>© 2026 Genome Gazing · Reader’s Companion — 独立研读档案，与 Anthropic 无关</span><span>Snapshot {SNAPSHOT_DATE}</span></div></div>
</footer>'''

def page(root, active, title_zh, title_en, body, desc='', og_image='', og_path=''):
    return f'''<!doctype html>
<html lang="zh-CN" data-lang="zh">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title_zh)}</title>
<meta name="description" content="{esc(desc)}">
<meta property="og:title" content="{esc(title_zh)}">
<meta property="og:type" content="website">
<meta property="og:url" content="{esc(SITE_URL + (og_path if og_path else ''))}">
{f'<meta property="og:image" content="{esc(SITE_URL + og_image)}">' if og_image else ''}
<meta name="twitter:card" content="summary_large_image">
<link rel="stylesheet" href="{root}assets/site.css">
<link rel="stylesheet" href="{root}assets/fonts/cjk.css">
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Crect width='32' height='32' rx='7' fill='%2311201B'/%3E%3Cg fill='none' stroke='%23ECEFE6' stroke-width='2.4' stroke-linecap='round'%3E%3Cpath d='M11 5c6 4 6 8 0 11s-6 7 0 11'/%3E%3Cpath d='M21 5c-6 4-6 8 0 11s6 7 0 11'/%3E%3C/g%3E%3C/svg%3E">
</head>
<body data-title-zh="{esc(title_zh)}" data-title-en="{esc(title_en)}">
{header(root, active)}
<main id="main">
{body}
</main>
{footer(root)}
<script>window.__UI = {ui_json()};</script>
<script src="{root}assets/site.js"></script>
</body>
</html>'''

# ----------------------------------------------------------------------------- home
def build_idiogram(root):
    """Signature element: 270 bands arranged into eight chapter rows (a banded-karyotype motif, not real chromosomes)."""
    rows = []
    for ch in CHAPTERS:
        items = [c for c in ordered if c['section'] == ch['id']]
        bands = []
        for c in items:
            st = state_of(c)
            cid = c['id']
            dc = CONT[cid]
            lab_zh = f'#{SEQ[cid]:03d} · {md_plain(dc.get("title_zh", ""))}'
            label = f'{lab_zh} ({SITE["zh"]["st-" + st]})'
            bands.append(
                f'<a class="band {st}" style="--ch:var({ch["ch"]})" href="{root}c/{cid}/index.html" '
                f'data-seq="{SEQ[cid]:03d}" data-status="{st}" data-title-zh="{esc(lab_zh)}" data-title-en="{esc(md_plain(PAGES[cid]["body"]["title"]))}" '
                f'aria-label="{esc(label)}"></a>')
        n_find = sum(1 for c in items if state_of(c) == 'finding')
        n_test = sum(1 for c in items if state_of(c) == 'testing')
        foot_bits = []
        if n_find: foot_bits.append(f'<span class="f seal">{n_find} 项发现</span>')
        if n_test: foot_bits.append(f'<span class="f">{n_test} 项验证中</span>')
        rows.append(f'''<div class="chrom" style="--ch:var({ch["ch"]})">
  <a class="lbl" href="{root}catalog/index.html?sec={ch['id']}"><span class="rn">{ch['no']:02d}</span><span class="nm">{both(esc(ch['zh']), esc(ch['en']))}</span><span class="ct">{len(items)}</span></a>
  <div class="track" role="list">{''.join(bands)}</div>
</div>''')
    legend = f'''<div class="legend">
  <span><i class="swatch open" style="background:var(--ink-3)"></i>{both("待实验验证的猜想", "Conjecture awaiting test")}</span>
  <span><i class="swatch testing" style="color:var(--ink-3)"></i>{both("正在被验证（有条纹）", "Being tested (hatched)")}</span>
  <span><i class="swatch finding" style="color:var(--seal);background:var(--seal)"></i>{both("已获实验支持（朱印）", "Experimentally supported (seal)")}</span>
  <span style="margin-left:auto">{both("每一条带 = 一条猜想，按目录顺序排列；悬停或聚焦查看标题，点击进入研读", "One band = one conjecture, in catalog order. Hover or focus for its title; click to open")}</span>
</div>'''
    return f'''<section class="idiogram" aria-label="All 270 conjectures at a glance">
  <div class="top"><h2>{both("八章 · 270 条猜想一览", "Eight chapters, 270 conjectures at a glance")}</h2><span class="hint">{both("Catalog I · Genome Gazing 全目录", "The complete Catalog I · Genome Gazing")}</span></div>
  {''.join(rows)}
  {legend}
</section>'''

def status_pills(c, lang):
    st = state_of(c)
    if st == 'finding':
        return f'<span class="pill finding"><i class="d" style="background:currentColor"></i>{both("已获实验支持", "Experimentally supported")}</span>'
    if st == 'testing':
        return f'<span class="pill testing"><i class="d" style="background:currentColor"></i>{both("正在验证中", "Being tested")}</span>'
    return f'<span class="pill"><i class="d"></i>{both("待验证的猜想", "Conjecture")}</span>'

def approach_pill(d):
    a = d.get('approach', 'both')
    label = {'wet': ('以湿实验为主', 'Mainly wet lab'), 'dry': ('以数据分析为主', 'Mainly data analysis'), 'both': ('湿实验 + 数据分析', 'Wet lab + data analysis')}[a]
    return f'<span class="pill {a}"><i class="d" style="background:currentColor"></i>{both(label[0], label[1])}</span>'

def diff_pill(d):
    df = d.get('difficulty', 'medium')
    lab = {'low': ('难度 低', 'Difficulty low'), 'medium': ('难度 中', 'Difficulty medium'), 'high': ('难度 高', 'Difficulty high')}[df]
    return f'<span class="pill diff">{both(lab[0], lab[1])}</span>'

def build_home():
    s = SITE
    n_svg_home = sum(1 for c in ordered for f in PAGES[c['id']].get('files', []) if f['name'].endswith('.svg'))
    findings = [c for c in ordered if state_of(c) == 'finding']
    testing = [c for c in ordered if state_of(c) == 'testing']
    n_exp = sum(len(CONT[c['id']].get('experiments', [])) for c in ordered)
    n_wet = sum(1 for c in ordered for e in CONT[c['id']].get('experiments', []) if e.get('type') == 'wet')
    n_dry = sum(1 for c in ordered for e in CONT[c['id']].get('experiments', []) if e.get('type') == 'dry')
    n_charts = sum(1 for c in ordered for f in PAGES[c['id']].get('files', []) if f['name'].endswith('.svg'))
    hero = f'''<section class="hero"><div class="wrap">
  <div class="kicker"><span class="dot"></span>{both("Claude Conjectures · Catalog I · Genome Gazing · Life Sciences", "Claude Conjectures · Catalog I · Genome Gazing · Life Sciences")}</div>
  <h1><span class="lang-zh">基因组凝望</span><span class="lang-en">Genome <span class="thin">Gazing</span></span></h1>
  <div class="deck">
    <p class="lead"><span class="lang-zh"><strong>270 条由 AI 代理从公开生物数据中发掘的候选发现</strong>，被 Anthropic 整理成一份开放目录，等待实验检验。本站是它的独立研读档案：每条猜想都有中英双语的背景综述、证据细读，以及一份可操作的验证实验方案——湿实验与数据分析并举。</span><span class="lang-en"><strong>270 candidate discoveries</strong>, surfaced by teams of Claude agents from public biological data and published by Anthropic as an open catalog awaiting experimental test. This is an independent reader’s companion: every conjecture gets a bilingual background briefing, a close reading of the evidence, and an actionable validation plan — wet-lab and computational.</span></p>
    <div class="side"><span class="lang-zh">原站只有英文，且每条以证据摘要为主。本档案补上三样东西：<strong>前因后果</strong>（为什么这个问题重要）、<strong>批判性解读</strong>（证据强在哪、弱在哪），以及<strong>下一步怎么做</strong>。</span><span class="lang-en">The original catalog is English-only and terse. This companion adds three things to each entry: the <strong>background</strong> (why the question matters), a <strong>critical reading</strong> (where the evidence is strong, and where it is not), and <strong>what to do next</strong>.</span></div>
  </div>
  <div class="actions">
    <a class="btn" href="catalog/index.html"><span class="lang-zh">浏览全部 270 条猜想</span><span class="lang-en">Explore all 270 conjectures</span><span class="arr">→</span></a>
    <a class="btn ghost" href="c/{findings[0]['id']}/index.html"><span class="lang-zh">先读 4 条已获实验支持的发现</span><span class="lang-en">Start with the 4 experimentally supported findings</span></a>
    <a class="btn ghost" href="methods/index.html"><span class="lang-zh">方法与发布</span><span class="lang-en">Methods &amp; release</span></a>
  </div>
  {build_idiogram('')}
</div></section>'''
    stats = f'''<div class="wrap"><div class="stats">
  <div class="st"><div class="num">270</div><div class="cap">{both("条猜想，分 8 章", "conjectures in 8 chapters")}</div></div>
  <div class="st seal"><div class="num">{len(findings)}</div><div class="cap">{both("条已获直接实验支持（finding）", "supported by direct experiments (findings)")}</div></div>
  <div class="st"><div class="num">{len(testing)}</div><div class="cap">{both("条正在被实验室验证中", "being tested by labs right now")}</div></div>
  <div class="st"><div class="num">{n_exp}<small>条</small></div><div class="cap">{both(f"验证实验设计（湿实验 {n_wet} · 数据分析 {n_dry}）", f"proposed validation experiments ({n_wet} wet · {n_dry} dry)")}</div></div>
  <div class="st"><div class="num">{n_charts}<small>幅</small></div><div class="cap">{both("原站矢量图表，全部本地化", "original vector figures, bundled locally")}</div></div>
</div></div>'''

    # feature: findings
    def fcard(c, big=False):
        cid = c['id']; d = CONT[cid]; b = PAGES[cid]['body']
        ch = ch_of(c)
        thumb = ''
        if big:
            thumb = f'<div class="thumb"><img src="assets/img/{cid}/figure.svg" alt="" loading="lazy"></div>'
        return f'''<a class="fcard{' big' if big else ''}" href="c/{cid}/index.html" style="{ch_style(c)}">
  {thumb}
  <div class="meta"><span class="pill finding"><i class="d" style="background:currentColor"></i>{both("已获实验支持", "Experimentally supported")}</span><span class="pill chap"><i class="d" style="background:currentColor"></i>{both(esc(ch['zh']), esc(ch['en']))}</span></div>
  <h3>{both(inline_md(d['title_zh']), inline_md(b['title']))}</h3>
  <p>{both(inline_md(d['card_text_zh']), inline_md(b['card']['text']))}</p>
  <span class="go">{both("阅读研读正文与实验证据", "Read the dossier and the experimental evidence")} <span aria-hidden="true">→</span></span>
</a>'''
    f_sorted = sorted(findings, key=lambda c: (0 if c['id'] == '31' else 1, SEQ[c['id']]))
    feat_cards = fcard(f_sorted[0], big=True) + ''.join(fcard(c) for c in f_sorted[1:])
    findings_sec = f'''<section class="sec"><div class="wrap">
  <div class="sec-head"><h2>{both("已经通过实验检验的四条", "Four that already passed the test")}</h2><span class="sub">{both("Anthropic 在 2026 年 10–12 月通过无细胞体系、纯化酶与体外自剪接实验直接检验了四条猜想，它们的状态由 conjecture 升为 finding。", "Between October and December 2026 Anthropic tested four conjectures directly — with cell-free assays, purified enzymes and in-vitro self-splicing; their status was upgraded from conjecture to finding.")}</span><a class="more" href="catalog/index.html?status=supported">{both("在目录中查看", "See in catalog")} →</a></div>
  <div class="feature">{feat_cards}</div>
</div></section>'''

    # testing list
    tl = []
    for c in testing:
        cid = c['id']; d = CONT[cid]; b = PAGES[cid]['body']
        t_en = outcome_meta(c)
        who = re.sub(r'^Being tested\s*', '', t_en)
        who = re.sub(r'\s*Test under way.*$', '', who).strip()
        who = re.sub(r'^by\s*', '', who)
        note = ''
        if 'Test under way' in t_en:
            note = t_en.split('Test under way:')[-1].strip()
        tl.append(f'''<a class="trow" href="c/{cid}/index.html" style="{ch_style(c)}"><span class="no">#{SEQ[cid]:03d}</span><span class="tt">{both(inline_md(d['title_zh']), inline_md(b['title']))}</span><span class="who">{esc(who) if who else both("验证中", "being tested")}</span></a>''')
    testing_sec = f'''<section class="sec"><div class="wrap">
  <div class="sec-head"><h2>{both("已有团队接手：正在验证中的 18 条", "Picked up: 18 conjectures now being tested")}</h2><span class="sub">{both("原站标注“Being tested”的条目——已有实验室（包括 Anthropic 内部团队与多所大学）着手检验。点击查看我们的实验设计是否与之不谋而合。", "Entries the original site marks “Being tested” — labs including Anthropic’s own team and several universities have started work. Open them to compare our proposed designs.")}</span></div>
  <div class="tlist">{''.join(tl)}</div>
</div></section>'''

    # chapters
    ch_cards = []
    for ch in CHAPTERS:
        items = [c for c in ordered if c['section'] == ch['id']]
        nf = sum(1 for c in items if state_of(c) == 'finding'); nt = sum(1 for c in items if state_of(c) == 'testing')
        ex = items[0]['id']
        ch_cards.append(f'''<a class="chap" href="catalog/index.html?sec={ch['id']}" style="--ch:var({ch['ch']})">
  <div class="top"><span>{both(f'第 {ch["no"]} 章', ['Chapter I','Chapter II','Chapter III','Chapter IV','Chapter V','Chapter VI','Chapter VII','Chapter VIII'][ch['no']-1])}</span><span class="n">{len(items)} {both("条", "entries")}</span></div>
  <h3>{both(esc(ch['zh']), esc(ch['en']))}</h3>
  <div class="en-name">{both(esc(ch['en']), esc(ch['zh']))}</div>
  <p>{both(esc(ch['zh_blurb']), esc(ch['en_blurb']))}</p>
  <div class="foot"><span class="f">{both(f"含 {nf} 项发现 · {nt} 项验证中", f"{nf} finding{'s' if nf!=1 else ''} · {nt} being tested")}</span></div>
</a>''')
    chapters_sec = f'''<section class="sec"><div class="wrap">
  <div class="sec-head"><h2>{both("八章：从遗传密码到人类生物学", "Eight chapters, from the genetic code to human biology")}</h2><span class="sub">{both("目录按主题组织。每一章的颜色贯穿全站——首页的章节色带、卡片边线与标签都使用同一套色系。", "The catalog is organised by theme. Each chapter has one hue used throughout the site — on the chapter bands above, the card edges and the pills.")}</span></div>
  <div class="chapters">{''.join(ch_cards)}</div>
</div></section>'''

    how = f'''<section class="sec"><div class="wrap">
  <div class="sec-head"><h2>{both("如何研读一条猜想", "How to read an entry")}</h2><span class="sub">{both("每条猜想页面都按同样的顺序展开，中英文一键切换，原文完整保留。", "Every entry follows the same order, switches between Chinese and English in one click, and keeps the complete original record.")}</span></div>
  <div class="steps">
    <div class="step"><div class="k">01 · {both("背景", "Background")}</div><h3>{both("它为什么值得一问", "Why the question matters")}</h3><p>{both("把猜想放回学科脉络：教科书怎么说、此前有谁知道什么、数据里的异常在哪里、若成立意味着什么。", "Places the conjecture in its field: what textbooks say, what was already known, where the data depart from expectation, and what it would mean if true.")}</p></div>
    <div class="step"><div class="k">02 · {both("证据", "Evidence")}</div><h3>{both("证据能推到哪一步", "How far the evidence goes")}</h3><p>{both("逐条拆解原站的支持证据与作者自陈的局限，指出最强的一环和最大的替代解释，给出有理由的强弱判断。", "Walks through each line of original evidence and the authors’ own stated limitations, names the strongest link and the biggest alternative explanation, and gives a reasoned verdict.")}</p></div>
    <div class="step"><div class="k">03 · {both("验证", "Validation")}</div><h3>{both("怎样把它证实或证伪", "How to confirm or refute it")}</h3><p>{both("3–5 个按性价比排序的实验设计：湿实验写清体系、样本、对照与读出；数据分析写清数据集、零模型与判定阈值——每个都附带明确的证伪标准。", "Three to five experiments ordered by cost and decisiveness: wet-lab designs name systems, samples, controls and readouts; dry designs name datasets, null models and decision rules — each with an explicit falsification criterion.")}</p></div>
  </div>
</div></section>'''
    desc_zh = '对 Anthropic Claude Conjectures《基因组凝望》全部 270 条猜想的中英双语研读：背景综述、证据解读与验证实验设计。'
    body = hero + stats + findings_sec + testing_sec + chapters_sec + how
    open(os.path.join(OUT, 'index.html'), 'w').write(page('', 'home', '基因组凝望 · Claude 猜想研读档案', 'Genome Gazing · Reader’s Companion to the Claude Conjectures', body, desc_zh, og_image='assets/img/31/share.png'))

# ----------------------------------------------------------------------------- catalog
def build_catalog():
    s = SITE
    ch_chips = f'<button class="chip" type="button" data-filter="sec" data-val="all" aria-pressed="true">{both("全部", "All")}</button>' + ''.join(
        f'<button class="chip" type="button" data-filter="sec" data-val="{ch["id"]}" aria-pressed="false" style="--ch:var({ch["ch"]})"><i class="sw"></i>{both(esc(ch["zh"]), esc(ch["en"]))}</button>' for ch in CHAPTERS)
    n_find = sum(1 for c in ordered if state_of(c) == 'finding'); n_test = sum(1 for c in ordered if state_of(c) == 'testing'); n_conj = len(ordered) - n_find - n_test
    st_chips = (f'<button class="chip" type="button" data-filter="status" data-val="all" aria-pressed="true">{both("全部", "All")}</button>'
                f'<button class="chip" type="button" data-filter="status" data-val="supported" aria-pressed="false">{both("已获实验支持", "Supported findings")} <span class="c">{n_find}</span></button>'
                f'<button class="chip" type="button" data-filter="status" data-val="testing" aria-pressed="false">{both("正在验证中", "Being tested")} <span class="c">{n_test}</span></button>'
                f'<button class="chip" type="button" data-filter="status" data-val="conjecture" aria-pressed="false">{both("待验证", "Awaiting test")} <span class="c">{n_conj}</span></button>')
    ap_chips = (f'<button class="chip" type="button" data-filter="approach" data-val="all" aria-pressed="true">{both("全部", "All")}</button>'
                f'<button class="chip" type="button" data-filter="approach" data-val="wet" aria-pressed="false">{both("以湿实验为主", "Wet lab")}</button>'
                f'<button class="chip" type="button" data-filter="approach" data-val="dry" aria-pressed="false">{both("以数据分析为主", "Data analysis")}</button>'
                f'<button class="chip" type="button" data-filter="approach" data-val="both" aria-pressed="false">{both("湿 + 干", "Both")}</button>')
    sort_ctl = f'''<label class="sort-box" for="cat-sort"><span class="sort-k">{both("按验证难度排序", "Sort by validation difficulty")}</span><span class="select-wrap"><select id="cat-sort" name="sort" aria-label="按验证难度排序 / Sort by validation difficulty" data-aria-zh="按验证难度排序" data-aria-en="Sort by validation difficulty"><option value="default" data-zh="目录顺序（默认）" data-en="Catalog order (default)">目录顺序（默认）</option><option value="diff-asc" data-zh="难度：低 → 高（最易入手在前）" data-en="Difficulty: low → high (easiest first)">难度：低 → 高（最易入手在前）</option><option value="diff-desc" data-zh="难度：高 → 低（最硬骨头在前）" data-en="Difficulty: high → low (hardest first)">难度：高 → 低（最硬骨头在前）</option></select><svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m6 9 6 6 6-6"/></svg></span></label>'''
    df_counts = collections.Counter(CONT[c['id']].get('difficulty', 'medium') for c in ordered)
    sort_hint = both(f"难度为编者对验证技术/成本/周期的评估：低 {df_counts['low']} 条 · 中 {df_counts['medium']} 条 · 高 {df_counts['high']} 条", f"Difficulty is the editors’ estimate of technical, cost and time demands: low {df_counts['low']} · medium {df_counts['medium']} · high {df_counts['high']}")
    cards = []
    for c in ordered:
        cid = c['id']; d = CONT[cid]; b = PAGES[cid]['body']; ch = ch_of(c); st = state_of(c)
        topics = ' '.join(b.get('topics', []))
        search_en = ' '.join([md_plain(b['title']), md_plain(b['card']['text']), md_plain(b['card']['short']), topics, cid])
        search_zh = ' '.join([md_plain(d['title_zh']), md_plain(d['card_text_zh']), md_plain(d['card_short_zh']), topics])
        tags = status_pills(c, 'zh') + approach_pill(d) + diff_pill(d)
        orig_url = f'{SRC_SITE}/{cid}'
        dfv = d.get('difficulty', 'medium')
        cards.append(f'''<article class="ccard" style="{ch_style(c)}" data-id="{cid}" data-seq="{SEQ[cid]}" data-sec="{c['section']}" data-status="{st}" data-testing="{'1' if st=='testing' else '0'}" data-approach="{esc(d.get('approach','both'))}" data-diff="{esc(dfv)}" data-search-en="{esc(search_en)}" data-search-zh="{esc(search_zh)}">
  <div class="line"><span class="no">#{SEQ[cid]:03d}</span><span>{both(f"第 {ch['no']} 章", esc(ch['en']))}</span><span>· {cid}</span></div>
  <h3><a class="ctitle" href="../c/{cid}/index.html">{both(inline_md(d['title_zh']), inline_md(b['title']))}</a></h3>
  <p>{both(inline_md(d['card_text_zh']), inline_md(b['card']['text']))}</p>
  <div class="tags">{tags}<a class="orig-link" href="{esc(orig_url)}" target="_blank" rel="noopener" title="conjectures.claude.com/genome-gazing/{cid} — 原站条目 / original entry">{both("原站原文", "Original")} <span aria-hidden="true">↗</span></a></div>
</article>''')
    # full-text search index (loaded lazily by site.js on first keystroke)
    def _clean(t):
        return re.sub(r'\s+', ' ', t or '').strip()
    sidx = {}
    for c in ordered:
        cid = c['id']; d = CONT[cid]; b = PAGES[cid]['body']
        zh_parts = [md_plain(d.get('title_zh', '')), md_plain(d.get('card_text_zh', '')), md_plain(d.get('card_short_zh', '')), d.get('background_zh', ''), d.get('interpretation_zh', ''), d.get('validation_zh', '')]
        zh_parts += [md_plain(e.get(k, '')) for e in d.get('experiments', []) for k in ('name_zh', 'design_zh', 'readout_zh', 'falsify_zh')]
        en_parts = [md_plain(b['title']), md_plain(b['card']['text']), md_plain(b['card']['short']), d.get('background_en', ''), d.get('interpretation_en', ''), d.get('validation_en', '')]
        en_parts += [md_plain(e.get(k, '')) for e in d.get('experiments', []) for k in ('name_en', 'design_en', 'readout_en', 'falsify_en')]
        seen = set()
        for blk in b['blocks']:
            if blk['label'] in ('summary', 'evidence'):
                t = md_plain(blk.get('markdown', '') or '') + ' ' + md_plain(blk.get('heading', '') or '')
                if t not in seen:
                    seen.add(t); en_parts.append(t)
        zh = _clean(' · '.join(x for x in zh_parts if x))
        en = _clean(' · '.join(x for x in en_parts if x))
        # drop duplicated long sentences between zh and en slots is unnecessary: they are different languages
        sidx[cid] = [zh, en]
    os.makedirs(os.path.join(OUT, 'assets'), exist_ok=True)
    json.dump(sidx, open(os.path.join(OUT, 'assets', 'search-index.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    body = f'''<section class="page-head"><div class="wrap">
  <div class="crumbs"><a href="../index.html">{both("首页", "Home")}</a><span class="sep">/</span><span>{both("全部猜想", "All conjectures")}</span></div>
  <h1>{both("全部 270 条猜想", "All 270 conjectures")}</h1>
  <p class="sub">{both("按章节、状态与验证路径筛选，按验证难度排序，或输入任意关键词——基因、物种、过程、蛋白名中英文皆可；搜索覆盖原文全文与研读正文。每张卡片右下角的“原站原文 ↗”可直达 conjectures.claude.com 对应条目。按 <kbd>/</kbd> 快速聚焦搜索框。", "Filter by chapter, status and validation route, sort by validation difficulty, or type any keyword — gene, species, process or protein, in English or Chinese. Search covers the full original text and the editorial dossiers. The “Original ↗” link on each card opens the entry on conjectures.claude.com. Press <kbd>/</kbd> to jump to the search box.")}</p>
</div></section>
<div class="filters" id="filters"><div class="wrap">
  <button class="filter-toggle" type="button" id="filter-toggle" aria-expanded="false" aria-controls="filters">{both("筛选与搜索", "Filter &amp; search")} <span aria-hidden="true">▾</span></button><span class="cat-count-m" id="cat-count-m" aria-hidden="true"></span>
  <div class="row"><span class="lab">{both("章节", "Chapter")}</span><div class="chips-scroll">{ch_chips}</div></div>
  <div class="row opt"><span class="lab">{both("状态", "Status")}</span><div class="chips-scroll">{st_chips}</div><label class="search-box"><svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/></svg><input id="cat-q" type="search" autocomplete="off" data-ph-zh="搜索标题、正文、物种、基因、实验…" data-ph-en="Search titles, text, species, genes, experiments…" aria-label="搜索猜想 / Search conjectures"></label></div>
  <div class="row opt"><span class="lab">{both("路径", "Route")}</span><div class="chips-scroll">{ap_chips}<button class="chip" type="button" id="cat-reset" style="margin-left:4px">{both("重置筛选", "Reset")}</button></div><span class="cat-count" id="cat-count" aria-live="polite"></span></div>
  <div class="row opt sort-row"><span class="lab">{both("排序", "Sort")}</span><div class="sort-line">{sort_ctl}<span class="sort-hint">{sort_hint}</span></div></div>
</div></div>
<section><div class="wrap">
  <div class="cat-grid" id="cat-grid">{''.join(cards)}</div>
  <div class="empty" id="cat-empty" hidden><strong>{both("没有匹配的猜想", "Nothing matches")}</strong>{both("试试更宽泛的关键词，或点“重置筛选”。", "Try a broader keyword, or reset the filters.")}</div>
</div></section>'''
    os.makedirs(os.path.join(OUT, 'catalog'), exist_ok=True)
    open(os.path.join(OUT, 'catalog', 'index.html'), 'w').write(page('../', 'catalog', '全部猜想 · 基因组凝望', 'All conjectures · Genome Gazing', body, '全部 270 条猜想的双语目录，可按章节、状态与验证路径筛选。'))

# ----------------------------------------------------------------------------- detail
RAIL = [
    ('ov', ('概览', 'Overview'), True),
    ('bg', ('背景综述', 'Background'), False),
    ('ev', ('证据解读', 'Reading the evidence'), False),
    ('va', ('验证方案', 'How to test it'), False),
    ('rec', ('原文 · 译介', 'Original record & translation'), True),
    ('rel', ('延伸阅读', 'Related'), False),
]

def split_evidence(mdtext):
    """Split an original evidence block into body (with Limitations) and meta list."""
    t = mdtext or ''
    meta = ''
    m = re.search(r'\n\s*\n(?=- \*\*Data\*\*)', t)
    if m:
        meta = t[m.end():].strip()
        t = t[:m.start()].strip()
    lim = ''
    m2 = re.search(r'\*\*Limitations\.\*\*\s*(.+)$', t, re.S)
    if m2:
        lim = m2.group(1).strip()
        t = t[:m2.start()].strip()
    return t.strip(), lim, meta

def render_meta_list(meta):
    if not meta:
        return ''
    out = render_md(meta, cite=False)
    # style keys
    out = re.sub(r'<strong>(Data|Inputs|Method|Outputs)</strong>', r'<strong>\1</strong>', out)
    return out

def build_detail(c):
    cid = c['id']; d = CONT[cid]; j = PAGES[cid]; b = j['body']; ch = ch_of(c); st = state_of(c)
    root = '../../'
    img_base = f'{root}assets/img/{cid}/'
    prev_c = ordered[SEQ[cid] - 2] if SEQ[cid] > 1 else None
    next_c = ordered[SEQ[cid]] if SEQ[cid] < len(ordered) else None
    zh_title = md_plain(d['title_zh']) if d.get('title_zh') else md_plain(b['title'])
    en_title = md_plain(b['title'])

    # --- rail
    visible_keys = []
    for k, (z, e), always in RAIL:
        if always or (k == 'rel' and b.get('related')) or (k in ('bg', 'ev', 'va') and not d.get('placeholder')):
            visible_keys.append((k, z, e))
    rail_links = ''.join('<a href="#%s"><span class="rn">%02d</span><span>%s</span></a>' % (k, i, both(z, e)) for i, (k, z, e) in enumerate(visible_keys, 1))
    share_url = f'{SRC_SITE}/{cid}'
    rail = f'''<aside class="rail" aria-label="On this page"><div class="sticky">
  <div class="rlab">{both("本页目录", "On this page")}</div>
  {rail_links}
  <div class="rail-foot">
    <a class="btn ghost sm" href="{esc(share_url)}" target="_blank" rel="noopener">{both("原站条目 ↗", "Original entry ↗")}</a>
    <button class="btn ghost sm" type="button" data-copy="{esc(en_title)} — Claude Conjectures, Genome Gazing, {share_url}">{both("复制引用", "Copy citation")}</button>
  </div>
</div></aside>'''

    # --- header
    if d.get('placeholder'):
        ov_extra = f'<div class="pitfalls" style="margin-top:18px"><p>{both("本条的中英双语研读稿尚在撰写中，以下为原站记录的完整英文原文与中文要点预览。", "The bilingual editorial dossier for this entry is still being written; the complete original record is shown below.")}</p></div>'
    else:
        ov_extra = ''
    status_line = ''
    if st == 'finding':
        om = outcome_meta(c)
        mm = re.search(r'Tested by ([A-Z][^.]*?\d{4}|[A-Z][^.]*?)$', om)
        tested = mm.group(1).strip() if mm else 'Anthropic'
        status_line = f'<div class="status-callout finding"><span class="seal-badge">✦ {both("已获实验支持 · FINDING", "EXPERIMENTALLY SUPPORTED · FINDING")}</span><span>{both("由 " + esc(tested) + " 完成直接实验验证", "Direct experimental test by " + esc(tested))}</span></div>'
    elif st == 'testing':
        om = outcome_meta(c)
        status_line = f'<div class="status-callout testing"><span class="pill testing"><i class="d" style="background:currentColor"></i>{both("正在验证中", "Being tested")}</span><span>{both("原站标注：", "Original status: ")}{esc(om[:140])}</span></div>'

    head = f'''<div class="crumbs">
  <a href="{root}index.html">{both("首页", "Home")}</a><span class="sep">/</span><a href="{root}catalog/index.html">{both("全部猜想", "All conjectures")}</a><span class="sep">/</span><a href="{root}catalog/index.html?sec={c['section']}">{both(f"第 {ch['no']} 章 · " + esc(ch['zh']), "Ch. " + str(ch['no']) + " · " + esc(ch['en']))}</a><span class="sep">/</span><span>{cid}</span>
</div>
<header class="d-head">
  <h1>{both(inline_md(d['title_zh']), inline_md(b['title']))}</h1>
  <p class="lede">{both(inline_md(d['card_text_zh']), inline_md(b['card']['text']))}</p>
  <div class="pills">
    {status_pills(c, 'zh')}
    <span class="pill chap"><i class="d" style="background:currentColor"></i>{both(esc(ch['zh']), esc(ch['en']))}</span>
    {'' if d.get('placeholder') else approach_pill(d) + diff_pill(d)}
    <span class="meta-mini">No. {SEQ[cid]:03d} / 270 · id {cid} · v{j['version']} · {j['released_at'][:10]}</span>
  </div>
  {status_line}
  <div class="d-actions">
    <a class="btn orig sm" href="{esc(share_url)}" target="_blank" rel="noopener"><span class="lang-zh">在原站查看原始条目</span><span class="lang-en">View the original entry</span> <span class="arr">↗</span></a>
    <button class="btn ghost sm" type="button" data-copy="{esc(en_title)} — Claude Conjectures, Genome Gazing, {share_url}">{both("复制引用", "Copy citation")}</button>
    <span class="orig-url">{esc(share_url)}</span>
  </div>
  {ov_extra}
</header>'''

    # --- plate (original figure)
    fig_md = ''
    for blk in b['blocks']:
        if blk['label'] == 'figure':
            fig_md = blk.get('markdown', '')
    fig_cap = re.sub(r'!\[[^\]]*\]\([^)]+\)', '', fig_md).strip()
    plate = f'''<figure class="plate">
  <div class="img"><img src="{img_base}figure.svg" alt="Fig. 1: {esc(en_title)} / 图 1：{esc(zh_title)}" fetchpriority="high"></div>
  <figcaption><span class="cap-tag">{both("图 1 · 原站图注（英文原文）", "Fig. 1 · original legend")}</span>{render_md(fig_cap, img_base=img_base, cite=False) if False else inline_md_paras(fig_cap)}</figcaption>
</figure>'''

    # --- significance
    sig_zh = render_editorial(d.get('sig_zh', '')) if not d.get('placeholder') else ''
    sig_en = ''
    for blk in b['blocks']:
        if blk['label'] == 'significance':
            sig_en = render_md(blk['markdown'], img_base=img_base)
    sig = f'''<section class="sig" aria-label="Significance if true">
  <span class="k lang-zh">{both("若成立意味着什么", "")}</span><span class="k lang-en">{both("", "Significance if true")}</span>
  <div class="lang-zh">{sig_zh}</div><div class="lang-en prose">{sig_en}</div>
</section>'''

    # --- editorial sections
    def sec_block(sid, num, zh_h, en_h, tag_zh, tag_en, en_text, zh_text):
        if d.get('placeholder') or not (en_text or zh_text):
            return ''
        return f'''<section class="dsec" id="{sid}">
  <div class="dsec-head"><span class="num">{num:02d}</span><h2>{both(zh_h, en_h)}</h2><span class="tag">{both(tag_zh, tag_en)}</span></div>
  <div class="prose lang-en">{render_editorial(en_text)}</div>
  <div class="prose lang-zh">{render_editorial(zh_text)}</div>
</section>'''
    bg = sec_block('bg', 2, '背景综述', 'Background &amp; significance', '编者综述', 'Editorial briefing', d.get('background_en', ''), d.get('background_zh', ''))
    evr = sec_block('ev', 3, '证据解读', 'Reading the evidence', '批判性细读', 'Critical reading', d.get('interpretation_en', ''), d.get('interpretation_zh', ''))

    # validation block with experiments
    exps = d.get('experiments', [])
    exp_html = []
    for k, e in enumerate(exps, 1):
        typ = e.get('type', 'wet')
        exp_html.append(f'''<article class="exp {typ}">
  <div class="ehead"><h3>{both(inline_md(e['name_zh']), inline_md(e['name_en']))}</h3><span class="etype">{both("湿实验 · WET", "WET LAB") if typ == 'wet' else both("数据分析 · DRY", "DATA ANALYSIS")}</span></div>
  <dl>
    <div><dt>{both("设计", "Design")}</dt><dd>{both(inline_md(e['design_zh']), inline_md(e['design_en']))}</dd></div>
    <div><dt>{both("读出 · 阳性预期", "Readout if true")}</dt><dd>{both(inline_md(e['readout_zh']), inline_md(e['readout_en']))}</dd></div>
    <div class="falsify"><dt>{both("证伪标准", "Would refute it")}</dt><dd>{both(inline_md(e['falsify_zh']), inline_md(e['falsify_en']))}</dd></div>
  </dl>
</article>''')
    ap = d.get('approach', 'both'); df = d.get('difficulty', 'medium')
    n_wet = sum(1 for e in exps if e.get('type') == 'wet'); n_dry = len(exps) - n_wet
    va = ''
    if not d.get('placeholder'):
        va = f'''<section class="dsec" id="va">
  <div class="dsec-head"><span class="num">04</span><h2>{both("验证方案", "How to test it")}</h2><span class="tag">{both("编者提议 · 非原文", "Editorial proposal · not from the original")}</span></div>
  <div class="prose lang-en">{render_editorial(d.get('validation_en', ''))}</div>
  <div class="prose lang-zh">{render_editorial(d.get('validation_zh', ''))}</div>
  <div class="exp-summary" style="margin-top:26px">{approach_pill(d)}{diff_pill(d)}<span>{both(f"共 {len(exps)} 个互补实验：湿实验 {n_wet} 个 · 数据分析 {n_dry} 个；按“最具决定性 / 最低成本”排序", f"{len(exps)} complementary experiments — {n_wet} wet, {n_dry} dry — ordered from most decisive and cheapest to most ambitious")}</span></div>
  <div class="exp-list">{''.join(exp_html)}</div>
  <div class="pitfalls" style="margin-top:20px"><div class="k">⚠ {both("注意：容易踩的坑", "Caveats &amp; pitfalls")}</div><div class="lang-en"><p>{inline_md(d.get('pitfalls_en', ''))}</p></div><div class="lang-zh"><p>{inline_md(d.get('pitfalls_zh', ''))}</p></div></div>
</section>'''
    else:
        va = ''

    # --- original record
    blocks_html = []
    n_ev = 0
    for blk in b['blocks']:
        lab = blk['label']; mdt = blk.get('markdown', '') or ''
        if lab == 'figure' or lab == 'disclosure':
            continue
        if lab == 'outcome':
            blocks_html.append(f'<div class="block outcome-block"><span class="k-label">{both("原站状态说明", "Original status note")}</span><div class="prose">{render_md(mdt, img_base=img_base, cite=False)}</div></div>')
        elif lab == 'summary':
            blocks_html.append(f'<div class="block"><h3>{both("摘要（原文）", "Summary")}</h3><div class="prose">{render_md(mdt, img_base=img_base)}</div></div>')
        elif lab == 'evidence':
            n_ev += 1
            body, lim, meta = split_evidence(mdt)
            lim_html = f'<div class="limits"><strong>{both("局限性", "Limitations")}.</strong> {render_inline_md_keep(lim)}</div>' if lim else ''
            meta_html = f'<details class="ev-meta"><summary>{both("数据 · 输入 · 方法 · 输出", "Data · Inputs · Method · Outputs")}</summary><div class="prose">{render_meta_list(meta)}</div></details>' if meta else ''
            open_attr = ' open' if n_ev == 1 else ''
            blocks_html.append(f'''<details class="ev" id="ev-{n_ev}"{open_attr}><summary><span class="chev" aria-hidden="true">+</span><span><span class="ev-tag">{both(f"支持证据 {n_ev}", f"Supporting evidence {n_ev}")}</span>{inline_md(blk.get('heading', ''))}</span></summary><div class="ev-body"><div class="prose">{render_md(body, img_base=img_base)}</div>{lim_html}{meta_html}</div></details>''')
        elif lab == 'validation':
            n_ev += 1
            heading = blk.get('heading', '') or ''
            body, lim, meta = split_evidence(mdt)
            lim_html = f'<div class="limits"><strong>{both("局限性", "Limitations")}.</strong> {render_inline_md_keep(lim)}</div>' if lim else ''
            meta_html = f'<details class="ev-meta"><summary>{both("数据 · 输入 · 方法 · 输出", "Data · Inputs · Method · Outputs")}</summary><div class="prose">{render_meta_list(meta)}</div></details>' if meta else ''
            extra_h = ''
            if heading and not re.match(r'^(Experimental evidence|New in vitro|Cell-free|Animal intein|New assays)', heading):
                extra_h = f'<h4 style="font-family:var(--font-display);font-size:1.08rem;font-weight:560;margin:0 0 8px">{inline_md(heading)}</h4>'
            blocks_html.append(f'''<details class="ev" id="ev-{n_ev}" open><summary><span class="chev" aria-hidden="true">+</span><span><span class="ev-tag">{both("实验验证证据", "Experimental evidence")}</span>{both("已发表的直接实验检验", "Direct experimental test reported")}</span></summary><div class="ev-body">{extra_h}<div class="prose">{render_md(body, img_base=img_base)}</div>{lim_html}{meta_html}</div></details>''')
        elif lab == 'questions':
            # markdown numbered list -> keep; add class
            qh = render_md(mdt, img_base=img_base)
            qh = qh.replace('<ol>', '<ol class="followups">')
            blocks_html.append(f'<div class="block"><h3>{both("原作者提出的后续问题", "Potential follow-ups proposed by the authors")}</h3><div class="prose">{qh}</div></div>')
        elif lab in ('refs', 'references'):
            rh = render_md(mdt, img_base=img_base, ref_prefix='ref-')
            rh = rh.replace('<ol>', '<ol class="refs">')
            # ensure ids on <li>
            counter = [0]
            def _li(m):
                counter[0] += 1
                return f'<li id="ref-{counter[0]}">'
            rh = re.sub(r'<li>', _li, rh)
            blocks_html.append(f'<div class="block"><h3>{both("参考文献", "References")}</h3><div class="prose">{rh}</div></div>')
        elif lab == 'data':
            heading = blk.get('heading', '')
            dh = render_md(mdt, img_base=img_base, cite=False)
            blocks_html.append(f'<details class="ev datablock"><summary><span class="chev" aria-hidden="true">+</span><span><span class="ev-tag">{both("数据来源", "Data source")}</span>{inline_md(heading)}</span></summary><div class="ev-body"><div class="prose">{dh}</div></div></details>')
    # group data blocks inside a wrapper with its own heading
    html_joined = '\n'.join(blocks_html)
    # wrap consecutive datablock details
    def _wrap_data(m):
        return f'<div class="block"><h3>{both("数据与登录号", "Data sources &amp; accessions")}</h3><div class="datas">{m.group(0)}</div></div>'
    html_joined = re.sub(r'(<details class="ev datablock">.*?</details>\s*)+', _wrap_data, html_joined, flags=re.S)
    disclosure = next((blk.get('markdown', '') for blk in b['blocks'] if blk['label'] == 'disclosure'), '')
    disc_html = f'<p class="note" style="margin-top:6px">{both("披露：", "Disclosure: ")}{inline_md(disclosure)}</p>' if disclosure else ''
    related = b.get('related', []) or []
    rel_cards = ''
    if related:
        rc = []
        for rid in related:
            if rid in PAGES:
                rb = PAGES[rid]['body']
                rc.append(f'<a href="../{rid}/index.html">{both(inline_md(CONT[rid]["title_zh"]), inline_md(rb["title"]))}</a>')
        if rc:
            rel_cards = f'<div class="related" id="rel"><h3>{both("相关内容（原站关联条目）", "Related entries (linked on the original site)")}</h3><div class="rlist">{"".join(rc)}</div></div>'

    record = f'''<section class="record" id="rec">
  <div class="rhead"><h2>{both("原文记录与译介", "Original record &amp; translation")}</h2><span class="en">conjectures.claude.com/genome-gazing/{cid}</span></div>
  <p class="note">{both("以下为该猜想在原站的完整英文记录（摘要、支持证据、局限、后续问题、参考文献与数据来源），保留原文与引用编号；点击文中上标编号可跳转到对应参考文献。上方“背景综述 / 证据解读 / 验证方案”为本档案编者的独立撰写。", "Below is the complete English record from the original entry — summary, supporting evidence, limitations, follow-ups, references and data sources — with its citation numbers preserved; click a superscript to jump to its reference. The Background, Reading and Validation sections above are independent editorial writing.")}</p>
  {html_joined}
  {disc_html}
  {rel_cards}
</section>'''

    # prev/next
    pn = '<nav class="pn" aria-label="Previous and next conjecture">'
    if prev_c:
        pb = PAGES[prev_c['id']]['body']; pd = CONT[prev_c['id']]
        pn += f'<a class="prev" href="../{prev_c["id"]}/index.html" style="{ch_style(prev_c)}"><span class="dir">← {both("上一条", "Previous")} · #{SEQ[prev_c["id"]]:03d}</span><span class="ttl">{both(inline_md(pd["title_zh"]), inline_md(pb["title"]))}</span></a>'
    else:
        pn += '<span></span>'
    if next_c:
        nb = PAGES[next_c['id']]['body']; nd = CONT[next_c['id']]
        pn += f'<a class="next" href="../{next_c["id"]}/index.html" style="{ch_style(next_c)}"><span class="dir">{both("下一条", "Next")} · #{SEQ[next_c["id"]]:03d} →</span><span class="ttl">{both(inline_md(nd["title_zh"]), inline_md(nb["title"]))}</span></a>'
    pn += '</nav><div class="to-top"><a href="#main">↑ ' + both('回到顶部', 'Back to top') + '</a></div>'

    body = f'''<div class="detail-grid" style="{ch_style(c)}">
  {rail}
  <article>
    {head}
    <section class="dsec" id="ov" style="border-top:0;padding-top:0">
      {plate}
      {sig}
    </section>
    {bg}
    {evr}
    {va}
    {record}
    {pn}
  </article>
</div>'''
    tz = f'{zh_title} · 基因组凝望研读'
    te = f'{en_title} · Genome Gazing Companion'
    os.makedirs(os.path.join(OUT, 'c', cid), exist_ok=True)
    has_share = any(f['name'] == 'share.png' for f in j.get('files', []))
    open(os.path.join(OUT, 'c', cid, 'index.html'), 'w').write(page(root, '', tz, te, body, md_plain(d.get('card_text_zh') or b['card']['text']), og_image=(f'assets/img/{cid}/share.png' if has_share else ''), og_path=f'c/{cid}/'))

def render_inline_md_keep(text):
    """Render a single paragraph of original markdown inline (no <p> wrapper)."""
    out = render_md(text, cite=True)
    out = re.sub(r'^<p>|</p>\s*$', '', out.strip())
    return out

def inline_md_paras(text):
    """Figure legend: italic markdown allowed, inline citations kept."""
    out = render_md(text, cite=False)
    out = re.sub(r'^<p>|</p>\s*$', '', out.strip())
    return out

# ----------------------------------------------------------------------------- methods/about
def build_methods():
    s = SITE
    # stats
    sec_counts = collections.Counter(c['section'] for c in ordered)
    st_by_sec = collections.defaultdict(collections.Counter)
    for c in ordered: st_by_sec[c['section']][state_of(c)] += 1
    ap_counts = collections.Counter(CONT[c['id']].get('approach', 'both') for c in ordered)
    df_counts = collections.Counter(CONT[c['id']].get('difficulty', 'medium') for c in ordered)
    exps = [e for c in ordered for e in CONT[c['id']].get('experiments', [])]
    types = collections.Counter(e.get('type') for e in exps)
    n_chars = sum(len(blk.get('markdown', '') or '') for c in ordered for blk in PAGES[c['id']]['body']['blocks'])
    n_ev = sum(1 for c in ordered for blk in PAGES[c['id']]['body']['blocks'] if blk['label'] == 'evidence')
    n_svg = sum(1 for c in ordered for f in PAGES[c['id']].get('files', []) if f['name'].endswith('.svg'))
    n_png = sum(1 for c in ordered for f in PAGES[c['id']].get('files', []) if f['name'].endswith('.png') and f['name'] != 'share.png')
    n_share = sum(1 for c in ordered for f in PAGES[c['id']].get('files', []) if f['name'] == 'share.png')
    n_refs = sum(1 for c in ordered for blk in PAGES[c['id']]['body']['blocks'] if blk['label'] == 'refs')
    rel = idx.get('revision')

    def bars(items, total, colors=None):
        out = ['<div class="bars">']
        for key, n, lab_zh, lab_en, colr in items:
            pct = 100.0 * n / total if total else 0
            out.append(f'<div class="bar-row" style="--ch:{colr}"><div class="nm"><i class="dot"></i><span>{both(lab_zh, lab_en)}</span></div><div class="bar-track"><i style="width:{pct:.1f}%;background:var(--ch)"></i></div><div class="val">{n}</div></div>')
        out.append('</div>')
        return ''.join(out)
    roman = ['I', 'II', 'III', 'IV', 'V', 'VI', 'VII', 'VIII']
    ch_bar = bars([(ch['id'], sec_counts[ch['id']], f"第 {ch['no']} 章 {ch['zh']}", f"Ch. {roman[ch['no']-1]} {ch['en']}", f"var({ch['ch']})") for ch in CHAPTERS], len(ordered))
    ap_bar = bars([('both', ap_counts['both'], '湿实验 + 数据分析', 'Wet lab + data analysis', 'var(--accent)'), ('wet', ap_counts['wet'], '以湿实验为主', 'Mainly wet lab', 'var(--teal)'), ('dry', ap_counts['dry'], '以数据分析为主', 'Mainly data analysis', 'var(--violet)')], len(ordered))
    df_bar = bars([('low', df_counts['low'], '低：数周、常规手段', 'Low: weeks, standard tools', 'var(--ok)'), ('medium', df_counts['medium'], '中：数月、专门技能', 'Medium: months, specialist skills', 'var(--amber)'), ('high', df_counts['high'], '高：新体系、高昂成本', 'High: new systems, costly', 'var(--seal)')], len(ordered))

    body_zh = f'''
<section class="page-head"><div class="article">
  <div class="crumbs"><a href="../index.html">首页</a><span class="sep">/</span><span>方法与发布</span></div>
  <h1 style="font-size:clamp(2.4rem,5vw,4rem);font-weight:500;letter-spacing:-.03em;line-height:1.05">方法与发布</h1>
  <p class="lead" style="margin-top:16px;color:var(--ink-2);font-size:1.14rem;line-height:1.65">这份档案是怎么做出来的：数据从哪来、编辑内容怎么写、验证方案依据什么原则设计，以及本站的局限。</p>
</div></section>
<div class="article">
  <h2>一、数据快照</h2>
  <p>本站的全部原站内容来自 <a href="https://conjectures.claude.com/genome-gazing/">conjectures.claude.com</a> 于 {SNAPSHOT_DATE} 的公开数据镜像（数据修订号 <code>{rel}</code>）：1 个合集、8 个章节、{len(ordered)} 条猜想页面（共 {n_ev} 段支持证据块；原文约 {n_chars/1e6:.1f} 百万字符）、{n_svg} 个 SVG 矢量图表（270 张总览图 + {n_svg-270} 张证据图）、{n_png} 张实验验证凝胶图与 {n_share} 张分享预览图，以及每条猜想的参考文献、数据来源与局限说明。另有 Anthropic 技术论文（Yoon et al. 2026）与“关于”页面作为背景资料。</p>
  <div class="stat-blocks">
    <div class="sblock"><h3>原站记录</h3><div class="big">{len(ordered)}<small> 条猜想 · {len(CHAPTERS)} 章</small></div><p>其中 {ap_counts and sum(1 for c in ordered if state_of(c)=='finding')} 条已获实验支持（finding），{sum(1 for c in ordered if state_of(c)=='testing')} 条标注“正在验证中”，其余 {sum(1 for c in ordered if state_of(c)=='conjecture')} 条等待检验。</p></div>
    <div class="sblock"><h3>本档案新增</h3><div class="big">{len(exps)}<small> 个验证实验设计 · {n_wet_total(exps)} 湿 / {n_dry_total(exps)} 干</small></div><p>每条猜想 3–5 个互补实验，外加中英双语的背景综述与证据解读，全部以 CC BY 4.0 发布。</p></div>
  </div>

  <h2>二、原站说了什么：Claude Conjectures 与“基因组凝望”</h2>
  <p>2026 年 12 月，Anthropic 的分子生物学团队公布了一个开放目录 <strong>Claude Conjectures</strong>（第一辑 <em>Genome Gazing</em>，《基因组凝望》，生命科学）。其做法是让成群的 Claude 代理在公开生物数据中自由探索、记录“线索”，再由科学家人工筛选、与代理一起加强或反驳，最终整理成 <strong>270 条猜想</strong>。按官方“关于”页的说法，这些猜想“有充分证据支持、经我们的科学家修订，但尚未经同行评审或实验证实”；“其中一些无疑会被证明是错的，另一些可能早已为科学家所知”。</p>
  <p>技术论文（Yoon et al. 2026）给出的规模数字是：各研究战役共产生约 <strong>230 万条</strong>独特线索，约 33.1 万条被标记为有希望并交由其他代理复审，约 6 万条提交人类审阅论坛，最终约 2,000 条被深入讨论、270 条入选。三个主要战役分别处理不同加工层次的数据：</p>
  <ul>
    <li><strong>基因组凝望（Genome Gazing）</strong>：把约 53.36 万个原核、真核与病毒基因组/contig 切成 1,540 万个不超过 64 kb 的窗口（6,010 亿个碱基），在不给工具、不给物种名的条件下让模型直接“阅读”序列与开放阅读框；这是最大的战役，贡献了多数线索。</li>
    <li><strong>重审 FLSHclust</strong>：让代理复查 127,994 个与重复阵列相关的蛋白簇，寻找原分析未描述的系统。</li>
    <li><strong>VIA-align 结构比对</strong>：代理自行编写的高速蛋白结构搜索程序，对 227 万个结构两两比对（2.6 万亿对）。</li>
  </ul>
  <p>四条猜想随后由 Anthropic 在无细胞体系中做了直接实验并升级为 <strong>finding</strong>（FRIDGE 噬菌体核酸酶、珊瑚中的类限制酶、动物基因组中的内含肽、大肠杆菌 Ebg 的天然底物）。论文还报告了“重新推导”测试：在隐去物种名、不给文献的条件下，最新模型在 99.7% 的尝试中能独立说出猜想的中心主张。其余条目仍待检验；原站对每条猜想开放研究资助申请（每组 12 万美元现金加 10 万美元 Claude 额度）。</p>

  <h2>三、本档案的编辑方法</h2>
  <p>我们先把原站 270 个页面的结构化数据（含证据块、局限、方法、输出、参考文献与数据来源）完整镜像、转为可读的“研究档案”，然后对每一条猜想撰写六部分内容：</p>
  <ol>
    <li><strong>标题、卡片与“若成立意味着什么”的中文译介</strong>——忠实对应原文。</li>
    <li><strong>背景综述</strong>（中英双语）——把猜想放回学科脉络：教科书事实、此前的已知与未知、数据中的异常、若成立的意义。事实均可在原站档案中找到出处。</li>
    <li><strong>证据解读</strong>（中英双语）——逐类拆解原站证据的方向与量级，结合原作者自陈的局限，给出有理由的强弱评估，并点出最大的替代解释。</li>
    <li><strong>验证方案</strong>（中英双语）——3–5 个按“最具决定性 / 最低成本”排序的实验，湿实验与数据分析并举；每个实验写明设计、阳性读出与证伪标准，并标注整体验证路径（湿/干/兼有）与难度（低/中/高）。</li>
    <li><strong>注意事项</strong>——针对该猜想特有的陷阱。</li>
    <li><strong>原文记录</strong>——原站英文全文（摘要、证据、局限、后续问题、参考文献、数据来源、披露）原样保留，可展开查阅。</li>
  </ol>
  <p>这些编辑内容由 Claude 代理在逐条通读原站档案后起草，并经自动化校验（字段、篇幅、结构、占位符检查）与人工抽查；证据解读中的事实性内容力求与原站档案一一对应，所有实验方案、难度评级与强弱判断均为<strong>编者的独立提议</strong>，不代表 Anthropic，也未经过同行评审。</p>

  <h2>四、全部猜想的分布</h2>
  <h3>按章节</h3>
  {ch_bar}
  <h3>按编者建议的验证路径</h3>
  {ap_bar}
  <h3>按编者评估的验证难度</h3>
  {df_bar}

  <h2>五、局限与免责声明</h2>
  <ul>
    <li>本档案与 Anthropic 无隶属或合作关系；原站猜想的著作权属于 Anthropic。</li>
    <li>原站明言其文本与图表由 AI 生成、经科学家修订；本档案的编辑内容同样有 AI 参与，可能存在误读、遗漏或措辞不当，引用前请对照原站记录。</li>
    <li>验证方案是“可以怎么做”的建议，不是可行性承诺；多数涉及未培养生物或新化学的猜想难度很高，方案中的技术路线与预期数值为编者的推断。</li>
    <li>数据快照日期为 {SNAPSHOT_DATE}；此后原站可能更新（例如更多猜想升级为 finding 或新增版本），本档案未自动同步。</li>
  </ul>

  <h2>六、许可与引用</h2>
  <p>本站代码以 MIT 许可发布；原创编辑内容（背景综述、证据解读、验证方案、中文译介）以 CC BY 4.0 发布；原始猜想文本、图表与数据版权归 Anthropic PBC 所有，按原站公开内容引用。引用某条猜想时请同时引用原站条目与对应技术论文：</p>
  <blockquote><p>Anthropic. (2026). <em>Claude Conjectures: Genome Gazing</em> (Catalog I). https://conjectures.claude.com/genome-gazing/（条目 #ID；摘录日期 {SNAPSHOT_DATE}）<br>Yoon, P. H., et al. (2026). Scaling agentic discovery reveals anomalous biological phenomena. Anthropic.</p></blockquote>
</div>'''

    body_en = f'''
<section class="page-head"><div class="article">
  <div class="crumbs"><a href="../index.html">Home</a><span class="sep">/</span><span>Methods &amp; release</span></div>
  <h1 style="font-size:clamp(2.4rem,5vw,4rem);font-weight:500;letter-spacing:-.03em;line-height:1.05">Methods &amp; release</h1>
  <p class="lead" style="margin-top:16px;color:var(--ink-2);font-size:1.14rem;line-height:1.65">How this companion was made: where the data come from, how the editorial content was written, the principles behind the validation plans, and the limits of the whole exercise.</p>
</div></section>
<div class="article">
  <h2>1. Data snapshot</h2>
  <p>All original material comes from a public-data mirror of <a href="https://conjectures.claude.com/genome-gazing/">conjectures.claude.com</a> taken on {SNAPSHOT_DATE} (data revision <code>{rel}</code>): one collection, eight chapters, {len(ordered)} conjecture pages ({n_ev} supporting-evidence blocks; about {n_chars/1e6:.1f} million characters of original text), {n_svg} vector figures (270 overview figures + {n_svg-270} evidence charts), {n_png} experimental-validation gels and {n_share} share previews, and for every entry its references, data sources and stated limitations. Anthropic’s technical paper (Yoon et al. 2026) and “About” page were used as background.</p>
  <div class="stat-blocks">
    <div class="sblock"><h3>Original record</h3><div class="big">{len(ordered)}<small> conjectures · {len(CHAPTERS)} chapters</small></div><p>{sum(1 for c in ordered if state_of(c)=='finding')} experimentally supported findings, {sum(1 for c in ordered if state_of(c)=='testing')} marked “being tested”, and {sum(1 for c in ordered if state_of(c)=='conjecture')} awaiting test.</p></div>
    <div class="sblock"><h3>Added by this companion</h3><div class="big">{len(exps)}<small> validation experiments · {n_wet_total(exps)} wet / {n_dry_total(exps)} dry</small></div><p>Three to five complementary experiments per conjecture, plus bilingual background briefings and evidence readings, released under CC BY 4.0.</p></div>
  </div>

  <h2>2. What the original site says: Claude Conjectures and Genome Gazing</h2>
  <p>In December 2026 Anthropic’s molecular-biology team released <strong>Claude Conjectures</strong>, an open catalog (Catalog I, <em>Genome Gazing</em>, life sciences). Teams of Claude agents explored public biological data and recorded “leads”; scientists then reviewed them with the agents to strengthen or refute them, curating <strong>270 conjectures</strong>. In the site’s own words, each is “well supported by evidence and has been refined by our scientists, but hasn’t been peer reviewed or confirmed by experiment. Some will undoubtedly prove false; others may already be known to scientists.”</p>
  <p>The technical paper (Yoon et al. 2026) reports the scale: the campaigns produced about <strong>2.3 million</strong> unique leads, about 331,000 were flagged as promising and re-reviewed by other agents, about 60,000 were posted to a forum for human review, about 2,000 were engaged with, and 270 were curated. Three main campaigns worked on data at different levels of processing:</p>
  <ul>
    <li><strong>Genome gazing</strong>: about 533,564 prokaryotic, eukaryotic and viral genomes and contigs were cut into 15.4 million windows of up to 64 kb (601 billion bases) and read directly by the models without tools or organism names — by far the largest campaign and the source of most leads.</li>
    <li><strong>Re-examination of FLSHclust</strong>: agents reviewed 127,994 repeat-associated protein clusters for systems the published analysis had not described.</li>
    <li><strong>VIA-align structure comparison</strong>: a fast structure-search program written by Claude agents, run all-by-all on 2.27 million structures (2.6 trillion pairs).</li>
  </ul>
  <p>Four conjectures were then tested directly by Anthropic in cell-free assays and upgraded to <strong>findings</strong> (FRIDGE phage nucleases, coral restriction-like nucleases, animal inteins, and the natural substrate of <em>E. coli</em> Ebg). A “rederivation” test found the latest model stated the central claim in 99.7% of attempts when given the underlying data with species names hidden and no literature access. The rest await testing; the original site invites grant applications (US$120,000 cash plus US$100,000 in Claude credits per conjecture).</p>

  <h2>3. How this companion was edited</h2>
  <p>We mirrored the structured data behind all 270 pages (evidence blocks, limitations, methods, outputs, references, data sources), turned each into a readable research dossier, and wrote six parts for every conjecture:</p>
  <ol>
    <li><strong>Chinese rendering of the title, card and “significance if true”</strong>, faithful to the original.</li>
    <li><strong>Background &amp; significance</strong> (bilingual): the textbook fact, what was and was not known, the anomaly in the data and the stakes. Every factual statement is traceable to the dossier.</li>
    <li><strong>Reading the evidence</strong> (bilingual): what each line of evidence shows and how strongly, weighed against the authors’ own stated limitations, with the strongest link and the biggest alternative explanation named.</li>
    <li><strong>How to test it</strong> (bilingual): three to five experiments ordered from most decisive and cheapest to most ambitious, mixing wet-lab and computational designs, each with a design, a positive readout and a falsification criterion, plus an overall route (wet / dry / both) and difficulty (low / medium / high).</li>
    <li><strong>Caveats &amp; pitfalls</strong> specific to the conjecture.</li>
    <li><strong>Original record</strong>: the complete English text from the original entry (summary, evidence, limitations, follow-ups, references, data sources, disclosures), preserved verbatim.</li>
  </ol>
  <p>The editorial content was drafted by Claude agents after reading each original dossier in full, then checked by automated validation (fields, lengths, structure, placeholders) and spot-checked by a human editor. Factual statements aim to mirror the original dossier one-to-one; all experiments, difficulty ratings and strength judgements are <strong>independent proposals of the editors</strong>, not of Anthropic, and are not peer reviewed.</p>

  <h2>4. The shape of the catalog</h2>
  <h3>By chapter</h3>
  {ch_bar}
  <h3>By proposed validation route</h3>
  {ap_bar}
  <h3>By estimated difficulty</h3>
  {df_bar}

  <h2>5. Limitations &amp; disclaimer</h2>
  <ul>
    <li>This companion is not affiliated with or endorsed by Anthropic; copyright in the original conjectures belongs to Anthropic.</li>
    <li>The original site notes its text and figures are AI-generated and revised by scientists; the editorial content here also involved AI and may contain misreadings, omissions or infelicities — check the original record before citing.</li>
    <li>Validation plans are suggestions for what could be done, not feasibility guarantees; many conjectures involve uncultured organisms or new chemistry, and the technical routes and expected magnitudes are the editors’ inferences.</li>
    <li>The snapshot is dated {SNAPSHOT_DATE}; later updates to the original site (new findings, new versions) are not synchronised automatically.</li>
  </ul>

  <h2>6. Licence &amp; citation</h2>
  <p>Site code is released under the MIT licence; original editorial content (background briefings, evidence readings, validation plans, Chinese renderings) under CC BY 4.0; the original conjecture texts, figures and data belong to Anthropic PBC and are quoted from the public catalog. When citing a conjecture, cite the original entry and the technical paper together:</p>
  <blockquote><p>Anthropic. (2026). <em>Claude Conjectures: Genome Gazing</em> (Catalog I). https://conjectures.claude.com/genome-gazing/ (entry #ID; accessed {SNAPSHOT_DATE})<br>Yoon, P. H., et al. (2026). Scaling agentic discovery reveals anomalous biological phenomena. Anthropic.</p></blockquote>
</div>'''
    body = f'<div class="lang-zh">{body_zh}</div><div class="lang-en">{body_en}</div>'
    os.makedirs(os.path.join(OUT, 'methods'), exist_ok=True)
    open(os.path.join(OUT, 'methods', 'index.html'), 'w').write(page('../', 'methods', '方法与发布 · 基因组凝望', 'Methods & release · Genome Gazing', body, '本档案的数据来源、编辑方法、局限与许可。'))

def n_wet_total(exps): return sum(1 for e in exps if e.get('type') == 'wet')
def n_dry_total(exps): return sum(1 for e in exps if e.get('type') == 'dry')

def build_about():
    body_zh = '''
<section class="page-head"><div class="article">
  <div class="crumbs"><a href="../index.html">首页</a><span class="sep">/</span><span>关于本档案</span></div>
  <h1 style="font-size:clamp(2.4rem,5vw,4rem);font-weight:500;letter-spacing:-.03em;line-height:1.05">关于本档案</h1>
  <p class="lead" style="margin-top:16px;color:var(--ink-2);font-size:1.14rem;line-height:1.65">一份围绕 Anthropic“Claude Conjectures · Genome Gazing”的独立、双语、可操作的研读档案。</p>
</div></section>
<div class="article">
  <h2>为什么做这件事</h2>
  <p>2026 年 12 月，Anthropic 把 270 条由 AI 代理从公开生物数据中发掘的“猜想”一次性公开，并为每条开放实验资助申请。这是一份罕见的科学文献：英文、密集、以证据为中心，却几乎没有交代每条猜想的来龙去脉，也没有告诉你如果要在自己的实验室里检验它，第一步该做什么。中文读者面对的隔阂更大。</p>
  <p>本档案试图补上三块：<strong>背景</strong>——把猜想放回它所处的生物学传统；<strong>解读</strong>——把原站的证据线索、作者自陈的局限与最大的替代解释摆在一起，给出可辩护的强弱判断；<strong>验证</strong>——为每一条猜想设计 3–5 个互补实验，湿实验与数据分析并举，写明读出与证伪标准。</p>
  <h2>编辑原则</h2>
  <ul>
    <li><strong>忠实于原文。</strong>背景与解读中的事实、数字、物种名、基因名与数据来源均取自原站条目，参考文献沿用原站编号。</li>
    <li><strong>建议是建议。</strong>所有实验设计、难度评级与强弱判断均为编者的独立提议，文中明确区分“原作者说了什么”与“我们认为可以怎么做”。</li>
    <li><strong>不回避弱点。</strong>每条解读都专门讨论原站列出的局限与最严重的替代解释——“修饰还是重分配”“组装假象还是真实缺失”“相关性还是机制”。</li>
    <li><strong>双语同源。</strong>中英文版本承载同样的信息与判断，中文不是逐句直译，而是同等的学术写作。</li>
    <li><strong>开放复用。</strong>原创编辑内容以 CC BY 4.0 发布，代码以 MIT 发布；原站内容版权归 Anthropic。</li>
  </ul>
  <h2>怎样参与</h2>
  <p>如果你是研究者：挑一条与你的体系有关的猜想，读“证据解读”里的局限，再看“验证方案”是否可行；原站为每条猜想提供资助申请通道（12 万美元现金 + 10 万美元 Claude 额度）。如果你是学生：每一条猜想都是一个微型的“科学推理”案例——先读摘要，自己想一想会怎么验证，再对照我们的方案。如果你发现本档案中的错误或遗漏，欢迎在项目仓库提交 issue。</p>
  <h2>致谢与声明</h2>
  <p>感谢 Anthropic 将猜想、证据、图表与数据来源完整公开。本档案为独立项目，与 Anthropic 无隶属或合作关系；文中观点不代表 Anthropic。原站文本与图表由 AI 生成并经其科学家修订；本档案的编辑内容同样由 AI 辅助起草并有人工校验，可能存在错误，引用前请以原站记录为准。</p>
</div>'''
    body_en = '''
<section class="page-head"><div class="article">
  <div class="crumbs"><a href="../index.html">Home</a><span class="sep">/</span><span>About</span></div>
  <h1 style="font-size:clamp(2.4rem,5vw,4rem);font-weight:500;letter-spacing:-.03em;line-height:1.05">About this companion</h1>
  <p class="lead" style="margin-top:16px;color:var(--ink-2);font-size:1.14rem;line-height:1.65">An independent, bilingual, actionable reader’s guide to Anthropic’s Claude Conjectures · Genome Gazing.</p>
</div></section>
<div class="article">
  <h2>Why this exists</h2>
  <p>In December 2026 Anthropic released 270 “conjectures” surfaced by Claude agents from public biological data, with grant funding open for each. It is an unusual kind of scientific document: English, dense, evidence-centred, and almost silent about where each conjecture comes from or what a lab should do first to test it. For a Chinese-speaking reader the gap is wider still.</p>
  <p>This companion fills in three things: <strong>background</strong> — the biological tradition the conjecture belongs to; <strong>reading</strong> — the lines of evidence, the authors’ own stated limitations and the biggest alternative explanations set side by side, with a defensible verdict on strength; and <strong>validation</strong> — three to five complementary experiments per conjecture, wet-lab and computational, each with a readout and a falsification criterion.</p>
  <h2>Editorial principles</h2>
  <ul>
    <li><strong>Faithful to the original.</strong> Facts, numbers, species, genes and data sources in the background and reading sections come from the original entries; citation numbers follow the originals.</li>
    <li><strong>Proposals are labelled as proposals.</strong> Every experiment, difficulty rating and strength judgement is an independent editorial proposal, clearly separated from what the original authors said.</li>
    <li><strong>Weaknesses are not hidden.</strong> Every reading discusses the stated limitations and the most serious alternative explanation — modification versus reassignment, assembly artefact versus real deletion, correlation versus mechanism.</li>
    <li><strong>One dossier, two languages.</strong> Chinese and English carry the same information and judgement; the Chinese is written as academic prose, not a sentence-by-sentence gloss.</li>
    <li><strong>Openly reusable.</strong> Original editorial content is CC BY 4.0 and code is MIT; the original material belongs to Anthropic.</li>
  </ul>
  <h2>How to take part</h2>
  <p>If you are a researcher: pick a conjecture close to your system, read the limitations in “Reading the evidence”, and see whether the validation plan is feasible; the original site accepts grant applications for each entry (US$120,000 cash plus US$100,000 in Claude credits). If you are a student: every conjecture is a miniature exercise in scientific reasoning — read the summary, decide how you would test it, then compare with our plan. If you find an error or omission here, open an issue on the project repository.</p>
  <h2>Acknowledgements &amp; disclaimer</h2>
  <p>We thank Anthropic for publishing the conjectures, evidence, figures and data sources in full. This companion is an independent project, not affiliated with or endorsed by Anthropic; views expressed are the editors’ own. The original text and figures are AI-generated and revised by Anthropic’s scientists; the editorial content here was likewise drafted with AI assistance and checked by a human editor, and may contain errors — the original record should be consulted before citing.</p>
</div>'''
    body = f'<div class="lang-zh">{body_zh}</div><div class="lang-en">{body_en}</div>'
    os.makedirs(os.path.join(OUT, 'about'), exist_ok=True)
    open(os.path.join(OUT, 'about', 'index.html'), 'w').write(page('../', 'about', '关于本档案 · 基因组凝望', 'About this companion · Genome Gazing', body, '关于本档案的缘起、编辑原则与免责声明。'))

def build_404():
    body = '''<section class="nf"><h1>404</h1><p><span class="lang-zh">没有找到这个页面。也许是一条尚未发布的猜想编号。</span><span class="lang-en">This page does not exist — perhaps a conjecture number not yet published.</span></p><a class="btn" id="home-link" href="./index.html"><span class="lang-zh">回到首页</span><span class="lang-en">Back to home</span></a><p style="margin-top:18px"><a id="cat-link" href="./catalog/index.html"><span class="lang-zh">浏览全部 270 条猜想</span><span class="lang-en">Browse all 270 conjectures</span></a></p></section>'''
    h = page('./', '', '404 · 基因组凝望', '404 · Genome Gazing', body)
    # 404 pages are served at arbitrary depths: resolve the site base from the path (works for root or /<repo>/ project pages)
    h = h.replace('</body>', """<script>(function(){var seg=location.pathname.split('/').filter(Boolean);var base=seg.length>1?('/'+seg[0]+'/'):'/';document.querySelectorAll('a[href^="./"]').forEach(function(a){a.href=base+a.getAttribute('href').slice(2);});})();</script>
</body>""")
    open(os.path.join(OUT, '404.html'), 'w').write(h)

# ----------------------------------------------------------------------------- main
def main():
    os.makedirs(OUT, exist_ok=True)
    # clean generated pages but keep assets dir handling inside copy_assets
    for d in ('catalog', 'methods', 'about', 'c'):
        p = os.path.join(OUT, d)
        if os.path.exists(p): shutil.rmtree(p)
    n = copy_assets()
    print('assets copied:', n)
    build_home(); print('home ok')
    build_catalog(); print('catalog ok')
    for c in ordered:
        build_detail(c)
    print('detail pages:', len(ordered))
    build_methods(); print('methods ok')
    build_about(); print('about ok')
    build_404()
    shutil.copy2(os.path.join(ROOT, 'README.md'), os.path.join(OUT, 'README.md')) if os.path.exists(os.path.join(ROOT, 'README.md')) else None
    if os.path.exists(os.path.join(ROOT, 'LICENSE')): shutil.copy2(os.path.join(ROOT, 'LICENSE'), os.path.join(OUT, 'LICENSE'))
    if os.path.exists(os.path.join(ROOT, 'CNAME')): shutil.copy2(os.path.join(ROOT, 'CNAME'), os.path.join(OUT, 'CNAME'))
    open(os.path.join(OUT, '.nojekyll'), 'w').write('')
    print('missing editorial:', missing)

if __name__ == '__main__':
    main()
