#!/usr/bin/env python3
"""Quick literature lookup for the revision pass (no API key needed).

Usage:
  python3 pipeline/litsearch.py epmc "free text query" [n]     # Europe PMC, sorted by relevance
  python3 pipeline/litsearch.py pubmed "term" [n]              # NCBI PubMed via E-utilities
  python3 pipeline/litsearch.py doi "10.xxxx/yyy"              # metadata for one DOI (Crossref)

Prints title, first author, journal, year, DOI/PMID for the top hits.
Network goes through curl; if a request fails the script exits non-zero with a message.
"""
import json, subprocess, sys, urllib.parse

def curl(url, timeout=25):
    r = subprocess.run(['curl', '-sS', '-m', str(timeout), '-A', 'genome-gazing-companion-editor/1.0', url], capture_output=True, text=True)
    if r.returncode != 0 or not r.stdout.strip():
        raise SystemExit(f'curl failed ({r.returncode}): {r.stderr.strip()[:200]}')
    return r.stdout

def epmc(q, n):
    url = 'https://www.ebi.ac.uk/europepmc/webservices/rest/search?query=' + urllib.parse.quote(q) + f'&format=json&pageSize={n}'
    d = json.loads(curl(url))
    print(f'hits: {d.get("hitCount")}')
    for r in d.get('resultList', {}).get('result', []):
        print(f'- {r.get("title","")[:160]} | {r.get("authorString","")[:40]} | {r.get("journalTitle","")} {r.get("pubYear","")} | doi:{r.get("doi","")} pmc:{r.get("pmcid","")} pmid:{r.get("pmid","")}')

def pubmed(q, n):
    ids = json.loads(curl('https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi?db=pubmed&retmode=json&retmax=' + str(n) + '&term=' + urllib.parse.quote(q)))['esearchresult']['idlist']
    if not ids:
        print('no hits'); return
    s = curl('https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esummary.fcgi?db=pubmed&retmode=json&id=' + ','.join(ids))
    res = json.loads(s)['result']
    for i in ids:
        r = res.get(i, {})
        au = (r.get('authors') or [{}])[0].get('name', '')
        print(f'- {r.get("title","")[:160]} | {au} | {r.get("fulljournalname") or r.get("source","")} {r.get("pubdate","")} | pmid:{i}')

def doi(d):
    r = json.loads(curl('https://api.crossref.org/works/' + urllib.parse.quote(d)))['message']
    au = (r.get('author') or [{}])[0]
    print(f'- {r.get("title",[""])[0][:160]} | {au.get("family","")} | {r.get("container-title",[""])[0]} {r.get("issued",{}).get("date-parts",[[""]])[0][0]} | doi:{d}')

if __name__ == '__main__':
    if len(sys.argv) < 3:
        print(__doc__); sys.exit(0)
    mode, q = sys.argv[1], sys.argv[2]
    n = int(sys.argv[3]) if len(sys.argv) > 3 else 5
    {'epmc': epmc, 'pubmed': pubmed, 'doi': doi}[mode](q, n) if mode != 'doi' else doi(q)
