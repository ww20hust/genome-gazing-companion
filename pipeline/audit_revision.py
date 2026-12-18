#!/usr/bin/env python3
"""Post-revision audit: compares content/*.json with a snapshot and checks consistency.
Usage: python3 pipeline/audit_revision.py <snapshot_dir> [--fix-terms]"""
import json, glob, os, re, sys, collections

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SNAP = sys.argv[1] if len(sys.argv) > 1 else None
FIX = '--fix-terms' in sys.argv

TERM_FIX = [
    (r'II 类内含子', 'II 型内含子'),
    (r'I 类内含子', 'I 型内含子'),
    (r'I 类核酶', 'I 型核酶'),
    (r'II 类核酶', 'II 型核酶'),
    (r'II 组内含子', 'II 型内含子'),
    (r'I 组内含子', 'I 型内含子'),
    (r'I 组核酶', 'I 型核酶'),
    (r'II 组核酶', 'II 型核酶'),
    (r'阿斯加德古菌', 'Asgard 古菌'),
    (r'反转录转座子', '逆转座子'),
    (r'限制性内切核酸酶', '限制酶'),
    (r'带电 tRNA', '氨酰化 tRNA'),
]

def zh_fields(d):
    for k in ('title_zh', 'card_short_zh', 'card_text_zh', 'sig_zh', 'background_zh', 'interpretation_zh', 'validation_zh', 'pitfalls_zh'):
        yield k, d[k]
    for i, e in enumerate(d['experiments']):
        for k in ('name_zh', 'design_zh', 'readout_zh', 'falsify_zh'):
            yield f'exp{i}.{k}', e[k]

def main():
    files = sorted(glob.glob(os.path.join(ROOT, 'content', '*.json')), key=lambda p: int(re.search(r'(\d+)\.json', p).group(1)))
    if FIX:
        nfix = 0
        for p in files:
            d = json.load(open(p, encoding='utf-8'))
            changed = False
            for k in ('title_zh', 'card_short_zh', 'card_text_zh', 'sig_zh', 'background_zh', 'interpretation_zh', 'validation_zh', 'pitfalls_zh'):
                s = d[k]
                for a, b in TERM_FIX:
                    s2 = re.sub(a, b, s)
                    if s2 != s: nfix += 1; s = s2; changed = True
                d[k] = s
            for e in d['experiments']:
                for k in ('name_zh', 'design_zh', 'readout_zh', 'falsify_zh'):
                    s = e[k]
                    for a, b in TERM_FIX:
                        s2 = re.sub(a, b, s)
                        if s2 != s: nfix += 1; s = s2; changed = True
                    e[k] = s
            if changed:
                json.dump(d, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=2); open(p, 'a').write('\n')
        print('term replacements:', nfix)

    term_counts = collections.Counter()
    changed_files = 0; changed_fields = collections.Counter(); exp_delta = 0
    ap_change = []; df_change = []; flags = []
    for p in files:
        d = json.load(open(p, encoding='utf-8')); cid = d['id']
        txt = ' '.join(v for _, v in zh_fields(d))
        for pat in ('I 类内含子', 'II 类内含子', 'I 类核酶', 'II 类核酶', 'II 组内含子', 'I 组内含子', '阿斯加德', '反转录转座子', '限制性内切核酸酶', '带电 tRNA', '充电 tRNA', '  '):
            if pat in txt: term_counts[pat] += txt.count(pat)
        # stray markdown / html / long English runs in zh fields
        for k, v in zh_fields(d):
            if re.search(r'</?[a-zA-Z]+', v): flags.append((cid, k, 'html tag'))
            if re.search(r'^\s*#', v, re.M): flags.append((cid, k, 'heading'))
            # duplicated adjacent clause, e.g. "在 X 中，在 X 中，"
            for m in re.finditer(r'([^，。；：\s]{6,30})[，,]\s*\1', v):
                flags.append((cid, k, 'dup: ' + m.group(0)[:40]))
            for m in re.finditer(r'([一-鿿]{8,24})[，,]?\s*。?\s*(?<![，,。；：])\1(?![，,。；：])', v):
                flags.append((cid, k, 'dup2: ' + m.group(0)[:40]))
        if SNAP:
            sp = os.path.join(SNAP, cid + '.json')
            if os.path.exists(sp):
                a = json.load(open(sp, encoding='utf-8'))
                if a != d:
                    changed_files += 1
                    for k in a:
                        if k == 'experiments' or a[k] == d.get(k): continue
                        changed_fields[k] += 1
                    if len(a['experiments']) != len(d['experiments']):
                        exp_delta += len(d['experiments']) - len(a['experiments'])
                    if a.get('approach') != d.get('approach'): ap_change.append((cid, a.get('approach'), d.get('approach')))
                    if a.get('difficulty') != d.get('difficulty'): df_change.append((cid, a.get('difficulty'), d.get('difficulty')))
                    if 'experiments' in a and len(a['experiments']) == len(d['experiments']):
                        for i, (x, y) in enumerate(zip(a['experiments'], d['experiments'])):
                            if x != y:
                                for k in x:
                                    if x.get(k) != y.get(k): changed_fields['exp.' + k] += 1
    print('files changed vs snapshot:', changed_files, '| exp count delta:', exp_delta)
    print('changed fields:', dict(changed_fields.most_common()))
    print('approach changes:', ap_change)
    print('difficulty changes:', df_change)
    print('remaining term variants:', dict(term_counts))
    print('flags:', flags[:20], 'total', len(flags))

if __name__ == '__main__':
    main()
