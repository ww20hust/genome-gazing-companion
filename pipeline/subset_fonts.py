#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Subset CJK fonts to the glyphs actually used on the site, emit pipeline/fonts/cjk/*.woff2 + cjk.css."""
import os, re, sys, json, glob, hashlib
from fontTools import subset
from fontTools.ttLib import TTFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONTS = os.path.join(ROOT, 'pipeline', 'fonts')
CJK = os.path.join(FONTS, 'cjk')
os.makedirs(CJK, exist_ok=True)

# ---- collect characters
chars = set()
def add(s):
    for ch in s:
        o = ord(ch)
        if o > 0x7F:  # non-ASCII (ASCII already in Latin fonts, but keep basic)
            chars.add(ch)
        elif ch.isprintable() and o >= 0x20:
            chars.add(ch)

srcs = []
srcs += glob.glob(os.path.join(ROOT, 'content', '*.json'))
srcs += [os.path.join(ROOT, 'pipeline', f) for f in ('strings.py', 'build_site.py') if os.path.exists(os.path.join(ROOT, 'pipeline', f))]
for p in srcs:
    add(open(p, encoding='utf-8').read())
# ensure core punctuation & digits
add('，。、；：？！“”‘’（）《》〈〉【】「」『』—…·～％＋－×÷°±²³→←↑↓↗↘✓✗⚠✦•–−′″№≈≤≥°µμΩαβγδΔλσπΣ†‡§¶©®™')
for i in range(0x20, 0x7f): chars.add(chr(i))
# some common characters likely to appear dynamically in JS
add('条共项第页全部正在验证中待已获实验支持难度低高低湿实验数据分析以主路径编者提议非原文尚无匹配请重置筛选搜索标题主题物种基因显示隐藏复制引用回到顶部上下一个返回')
add('发现验证中数字加载正在全文索引')
chars = ''.join(sorted(c for c in chars if c not in '\r\n\t'))
print('unique non-ASCII chars:', sum(1 for c in chars if ord(c) > 0x7F))

def do_subset(src, dst, display_name, weight_range=None, extra_text=''):
    opts = subset.Options()
    opts.flavor = 'woff2'
    opts.layout_features = ['*']
    opts.name_IDs = ['*']
    opts.notdef_outline = True
    opts.hinting = False
    opts.desubroutinize = True
    opts.drop_tables += ['DSIG']
    font = subset.load_font(src, opts)
    sub = subset.Subsetter(opts)
    sub.populate(text=chars + extra_text)
    sub.subset(font)
    subset.save_font(font, dst, opts)
    # rename family so CSS can reference predictably
    return os.path.getsize(dst)

def rename_font(path, family):
    f = TTFont(path)
    nm = f['name']
    for rec in list(nm.names):
        if rec.nameID in (1, 4, 6, 16):
            try:
                nm.setName(family, rec.nameID, rec.platformID, rec.platEncID, rec.langID)
            except Exception:
                pass
    f.save(path)

out = []
# --- v3 redesign (DeepMind-Science-inspired system): a sans pair and a serif pair.
#   UI / display: Noto Sans SC (wght 100-900)   ·  prose: Noto Serif SC (wght 200-900)
noto_sans_src = os.path.join(FONTS, 'NotoSansSC.ttf')
noto_serif_src = os.path.join(FONTS, 'NotoSerifSC.ttf')
if os.path.exists(noto_sans_src):
    dst = os.path.join(CJK, 'NotoSansSC-sub.woff2')
    sz = do_subset(noto_sans_src, dst, 'Noto Sans SC')
    print('NotoSansSC subset', round(sz/1024), 'KB')
    out.append("@font-face{font-family:'Noto Sans SC';font-style:normal;font-weight:100 900;font-display:swap;src:url('./NotoSansSC-sub.woff2') format('woff2')}")
if os.path.exists(noto_serif_src):
    dst = os.path.join(CJK, 'NotoSerifSC-sub.woff2')
    sz = do_subset(noto_serif_src, dst, 'Noto Serif SC')
    print('NotoSerifSC subset', round(sz/1024), 'KB')
    out.append("@font-face{font-family:'Noto Serif SC';font-style:normal;font-weight:200 900;font-display:swap;src:url('./NotoSerifSC-sub.woff2') format('woff2')}")
for oldname in ('LXGWWenKai-sub.woff2',):
    p_old = os.path.join(CJK, oldname)
    if os.path.exists(p_old):
        os.remove(p_old)
open(os.path.join(FONTS, 'cjk.css'), 'w').write('\n'.join(out) + '\n')
json.dump({'chars': len(chars), 'hash': hashlib.md5(chars.encode()).hexdigest()}, open(os.path.join(CJK, 'charset.json'), 'w'))
print('cjk.css written')
