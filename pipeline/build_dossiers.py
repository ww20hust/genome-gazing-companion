#!/usr/bin/env python3
"""Build readable research dossiers (markdown) from the mirrored conjectures data."""
import json, os, re, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MIRROR = os.path.join(ROOT, '_research', 'mirror')
OUT = os.path.join(ROOT, 'pipeline', 'dossiers')
os.makedirs(OUT, exist_ok=True)
idx = json.load(open(os.path.join(MIRROR, 'index.json')))
col = idx['collections'][0]['body']
sec_order = {s['id']: s['order'] for s in col['sections']}
cs = idx['conjectures']
from collections import defaultdict
by_sec = defaultdict(list)
for c in cs: by_sec[c['section']].append(c)
ordered = []
for s in sorted(col['sections'], key=lambda s: s['order']):
    ordered.extend(by_sec[s['id']])
assert len(ordered) == len(cs)
meta = []
for i, c in enumerate(ordered, 1):
    j = json.load(open(os.path.join(MIRROR, f"c/{c['id']}/v{c['current_version']}/page.json")))
    b = j['body']
    lines = []
    lines.append(f"# [{c['id']}] {b['title']}")
    lines.append('')
    lines.append(f"- Catalog position: {i} of {len(ordered)} | Chapter {sec_order[c['section']]}: {[s['title'] for s in col['sections'] if s['id']==c['section']][0]} | section id: {c['section']}")
    lines.append(f"- Status: {c['status']}" + (" | is_work_active: true (someone is actively testing)" if c.get('is_work_active') else ""))
    lines.append(f"- Card short: {b['card']['short']}")
    lines.append(f"- Card text: {b['card']['text']}")
    lines.append(f"- Topics: {', '.join(b.get('topics', []))}")
    lines.append('')
    labels = {'significance':'SIGNIFICANCE IF TRUE','summary':'SUMMARY','figure':'FIGURE CAPTION','evidence':'SUPPORTING EVIDENCE','questions':'POTENTIAL FOLLOW-UPS (original authors\' proposals)','references':'REFERENCES','data':'DATA SOURCES','outcome':'OUTCOME / STATUS','validation':'EXPERIMENTAL EVIDENCE (post-hoc validation)','disclosure':'DISCLOSURE'}
    for blk in b['blocks']:
        lab = blk['label']
        md = (blk.get('markdown') or '').strip()
        if lab == 'disclosure': continue
        heading = blk.get('heading', '')
        if lab == 'evidence':
            lines.append(f"## {labels[lab]}: {heading}")
        elif lab == 'data':
            lines.append(f"### DATA: {heading}")
        elif lab == 'validation':
            lines.append(f"## {labels[lab]}: {heading}")
        elif lab == 'outcome':
            lines.append(f"## {labels[lab]}")
        else:
            lines.append(f"## {labels[lab]}")
        # strip markdown images into [chart: name] markers
        md = re.sub(r'!\[([^\]]*)\]\(([^)]+)\)', lambda m: f"[chart: {m.group(2)}]", md)
        lines.append(md)
        lines.append('')
    txt = '\n'.join(lines)
    fn = os.path.join(OUT, f"{c['id']}.md")
    open(fn, 'w').write(txt)
    meta.append({'id': c['id'], 'seq': i, 'slug': f"c-{c['id']}", 'section': c['section'], 'chapter': sec_order[c['section']], 'status': c['status'], 'testing': bool(c.get('is_work_active')), 'title': b['title'], 'chars': len(txt)})
json.dump(meta, open(os.path.join(ROOT, 'pipeline', 'meta.json'), 'w'), indent=1, ensure_ascii=False)
print('dossiers', len(meta), 'avg chars', sum(m['chars'] for m in meta)//len(meta), 'min', min(m['chars'] for m in meta), 'max', max(m['chars'] for m in meta))
