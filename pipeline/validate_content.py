#!/usr/bin/env python3
"""Validate editorial content JSON files (content/<id>.json).
Usage: python3 pipeline/validate_content.py [files...]   (default: all content/*.json)
Exit code 0 if all valid."""
import json, os, re, sys, glob

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CJK = re.compile(r'[一-鿿]')
def cjk(s): return len(CJK.findall(s))
def words(s): return len(re.findall(r"[A-Za-z0-9µμ'’\-]+", s))

RULES = {
    # field: list of (check_fn, message)
    'title_zh': [(lambda v: 6 <= cjk(v) <= 60 and '“' not in v[:1], '6–60 CJK chars')],
    'card_short_zh': [(lambda v: 3 <= cjk(v) <= 30, '3–30 CJK chars')],
    'card_text_zh': [(lambda v: 12 <= cjk(v) <= 120, '12–120 CJK chars')],
    'sig_zh': [(lambda v: cjk(v) >= 80, '>=80 CJK chars')],
    'background_en': [(lambda v: words(v) >= 170, '>=170 EN words')],
    'background_zh': [(lambda v: cjk(v) >= 300, '>=300 CJK chars')],
    'interpretation_en': [(lambda v: words(v) >= 170, '>=170 EN words')],
    'interpretation_zh': [(lambda v: cjk(v) >= 300, '>=300 CJK chars')],
    'validation_en': [(lambda v: words(v) >= 100, '>=100 EN words')],
    'validation_zh': [(lambda v: cjk(v) >= 170, '>=170 CJK chars')],
    'pitfalls_en': [(lambda v: words(v) >= 30, '>=30 EN words')],
    'pitfalls_zh': [(lambda v: cjk(v) >= 50, '>=50 CJK chars')],
}
TEXT_FIELDS = list(RULES.keys()) + ['title_en']
EXP_EN = [('name_en', lambda v: 3 <= words(v) <= 16, '3–16 EN words'),
          ('design_en', lambda v: words(v) >= 28, '>=28 EN words'),
          ('readout_en', lambda v: words(v) >= 8, '>=8 EN words'),
          ('falsify_en', lambda v: words(v) >= 8, '>=8 EN words')]
EXP_ZH = [('name_zh', lambda v: 3 <= cjk(v) <= 40, '3–40 CJK chars'),
          ('design_zh', lambda v: cjk(v) >= 45, '>=45 CJK chars'),
          ('readout_zh', lambda v: cjk(v) >= 12, '>=12 CJK chars'),
          ('falsify_zh', lambda v: cjk(v) >= 14, '>=14 CJK chars')]

def validate(path):
    errs = []; warns = []
    try:
        d = json.load(open(path, encoding='utf-8'))
    except Exception as e:
        return [f'JSON parse error: {e}'], warns
    fid = os.path.splitext(os.path.basename(path))[0]
    if str(d.get('id')) != fid: errs.append(f"id field {d.get('id')!r} != filename {fid}")
    for f, rules in RULES.items():
        v = d.get(f)
        if not isinstance(v, str) or not v.strip(): errs.append(f'missing/empty {f}'); continue
        for fn, msg in rules:
            if not fn(v): errs.append(f'{f}: needs {msg} (has cjk={cjk(v)}, words={words(v)})')
        if re.search(r'^\s*#{1,6}\s', v, re.M): errs.append(f'{f}: contains markdown heading (#) — not allowed')
        if re.search(r'https?://', v): warns.append(f'{f}: contains URL')
        if 'TODO' in v or 'XXX' in v or '待补充' in v: errs.append(f'{f}: placeholder text')
    if d.get('approach') not in ('wet', 'dry', 'both'): errs.append('approach must be wet|dry|both')
    if d.get('difficulty') not in ('low', 'medium', 'high'): errs.append('difficulty must be low|medium|high')
    exps = d.get('experiments')
    if not isinstance(exps, list) or not (3 <= len(exps) <= 5):
        errs.append(f'experiments must be a list of 3–5 items (got {len(exps) if isinstance(exps, list) else type(exps).__name__})')
    else:
        types = set()
        for i, e in enumerate(exps):
            if not isinstance(e, dict): errs.append(f'experiments[{i}] not an object'); continue
            if e.get('type') not in ('wet', 'dry'): errs.append(f'experiments[{i}].type must be wet|dry')
            types.add(e.get('type'))
            for k, fn, msg in EXP_EN + EXP_ZH:
                v = e.get(k)
                if not isinstance(v, str) or not fn(v): errs.append(f'experiments[{i}].{k}: needs {msg}')
            for k in ('design_en', 'design_zh'):
                v = e.get(k) or ''
                if re.search(r'^\s*[-*]\s', v, re.M): warns.append(f'experiments[{i}].{k}: list formatting inside paragraph')
        if d.get('approach') == 'wet' and 'wet' not in types: errs.append('approach is wet but no wet experiment')
        if d.get('approach') == 'dry' and 'dry' not in types: errs.append('approach is dry but no dry experiment')
        if d.get('approach') == 'both' and not {'wet', 'dry'} <= types: errs.append('approach is both but experiments lack wet or dry')
    # length soft warnings
    for f, lim in (('background_en', 620), ('interpretation_en', 620), ('validation_en', 520), ('pitfalls_en', 220)):
        if isinstance(d.get(f), str) and words(d[f]) > lim: warns.append(f'{f} long ({words(d[f])} words; guide target <= {lim})')
    for f, lim in (('background_zh', 1500), ('interpretation_zh', 1500), ('validation_zh', 1100), ('pitfalls_zh', 480), ('sig_zh', 420)):
        if isinstance(d.get(f), str) and cjk(d[f]) > lim: warns.append(f'{f} long ({cjk(d[f])} CJK; guide target <= {lim})')
    # check other chinese fields present
    for k in ('pitfalls_en', 'pitfalls_zh'):
        if not isinstance(d.get(k), str) or not d[k].strip(): errs.append(f'missing {k}')
    return errs, warns

if __name__ == '__main__':
    files = sys.argv[1:] or sorted(glob.glob(os.path.join(ROOT, 'content', '*.json')))
    bad = 0
    for p in files:
        errs, warns = validate(p)
        if errs:
            bad += 1
            print(f'FAIL {os.path.basename(p)}')
            for e in errs: print('   ✗', e)
            for w in warns: print('   ! ', w)
    print(f'validated {len(files)} file(s): {len(files)-bad} ok, {bad} failed')
    sys.exit(1 if bad else 0)
