"""Prior-report checks for the 11 strongest new short-list stars not in the note (all requests in parallel).
OGLE EWS / KMTNet 2026 alerts; SIMBAD (5.4"); VSX and Gaia DR3 variability (2", CfA VizieR); the last N_ATELS ATels
scanned for positions within 60" and for "Roman"; arXiv listings since 2026-10-07; Skydex repo (local
clone, argv[1]) scanned for decimal, sexagesimal and J-name positions within 3", incl. gzip and parquet files.
A failed request is reported as "error", never as "none". Output: out/relaxed/new11_reports.csv
Usage: .venv/bin/python analysis/72_new11_reports.py SKYDEX_REPO [N_ATELS=0]
"""
import gzip, os, re, sys, time, importlib.util, requests, numpy as np, pandas as pd
from concurrent.futures import ThreadPoolExecutor, ProcessPoolExecutor
spec = importlib.util.spec_from_file_location('f29', 'analysis/29_ml_followup.py'); f29 = importlib.util.module_from_spec(spec); spec.loader.exec_module(f29)
L = pd.read_csv('out/relaxed/vet_shortlist_pool.csv')
L = L[L.known.isna() & (L.p5_F213.abs() >= 0.5) & ~L.tid.isin([3825, 5867, 6173])]
T = list(L[['tid', 'ra', 'dec']].itertuples(index=False)); RA, DE = L.ra.values, L.dec.values; TID = L.tid.values
NUM = re.compile(r'(2[67]\d\.\d{3,})[^\d\-+]{1,12}(-\s?[23]\d\.\d{3,})')
SX = re.compile(r'\b(17)[:h ]\s?(\d{2})[:m ]\s?(\d{2}(?:\.\d+)?)s?[^\d\-+\u2212]{0,12}[-\u2212]\s?(\d{2})[:d\u00b0 ]\s?(\d{2})[:m\' ]\s?(\d{2}(?:\.\d+)?)')
JN = re.compile(r'J(17)(\d{2})(\d{2}(?:\.\d+)?)-(\d{2})(\d{2})(\d{2}(?:\.\d+)?)')

def positions(s):
    p = [(float(a), float(b.replace(' ', ''))) for a, b in NUM.findall(s)]
    for m in SX.findall(s) + JN.findall(s):
        h, mi, se, d, dm, ds = map(float, m); p.append((15 * (h + mi / 60 + se / 3600), -(d + dm / 60 + ds / 3600)))
    return np.array(p).reshape(-1, 2)

def match(p, r):
    if not len(p): return []
    d = np.hypot((p[:, 0, None] - RA) * np.cos(np.radians(DE)), p[:, 1, None] - DE) * 3600
    return [int(TID[j]) for j in np.where((d < r).any(0))[0]]

def scan(p):
    try:
        if p.endswith('.parquet'):
            X = pd.read_parquet(p); c = [x for x in X.columns if X[x].dtype.kind == 'f']
            P = np.vstack([X[[a, b]].values for a in c for b in c if 'ra' in a.lower() and 'de' in b.lower()] or [np.empty((0, 2))])
        else:
            P = positions((gzip.open(p, 'rt', errors='ignore') if p.endswith('.gz') else open(p, errors='ignore')).read())
        return p, match(P, 3), len(P)
    except Exception as e: return p, f'error {type(e).__name__}', 0

def get(u, **k):
    for _ in range(2):
        try:
            r = requests.get(u, timeout=k.pop('timeout', 25), **k); r.raise_for_status(); return r.text
        except Exception as e: err = f'error {type(e).__name__}'
    return err

def simbad(t):
    q = f"SELECT main_id, otype FROM basic WHERE CONTAINS(POINT('ICRS',ra,dec),CIRCLE('ICRS',{t.ra},{t.dec},0.0015))=1"
    s = get(f29.SIMBAD_TAP, params=dict(request='doQuery', lang='adql', format='tsv', query=q))
    return s if s.startswith('error') else '; '.join(s.strip().splitlines()[1:]) or 'none'

def viz(a):
    t, c = a; s = get(f29.VIZIER, params={'-source': c, '-c': f'{t.ra} {t.dec}', '-c.rs': 2})
    if s.startswith('error') or '#INFO' not in s and '#' not in s: return 'error'
    return sum(1 for l in s.splitlines() if re.match(r'^\s*\d', l))

def atel(n):
    s = get(f'https://www.astronomerstelegram.org/?read={n}')
    if s.startswith('error') or f'#{n}' not in s: return n, 'error', [], False, ''      # an error or throttle page is not a clean result
    x = re.sub(r'<[^>]*>|&nbsp;', ' ', s); d = re.search(r'\bon\s+(\d{1,2} \w{3} 20\d\d);', x); ti = re.search(r'<title>(.*?)</title>', s, re.S)
    return n, d[1] if d else '', match(positions(x), 60), bool(re.search(r'Roman Space|Nancy Grace|\bRST\b|Roman/WFI', x)), ti[1].strip()[:110] if ti else ''

if __name__ == '__main__':
    ex = ThreadPoolExecutor(12); repo = sys.argv[1]
    fe = ex.submit(f29.events); fs = [ex.submit(simbad, t) for t in T]
    fv = {(t.tid, c): ex.submit(viz, (t, c)) for t in T for c in ('B/vsx/vsx', 'I/358/varisum')}
    NA = int(sys.argv[2]) if len(sys.argv) > 2 else 0; ids = [int(x) for x in re.findall(r'ATel (\d{5})', get('https://www.astronomerstelegram.org/?rss'))] if NA else []
    A = []      # one page every 5 s, stop at the first refusal: a 4-to-12-at-a-time scan got the IP blocked on 2026-12-22
    for n in range(max(ids), max(ids) - NA, -1) if ids else []:
        A.append(atel(n)); time.sleep(5)
        if A[-1][1] == 'error': break
    files = [os.path.join(r, f) for r, _, F in os.walk(repo) if '/.git' not in r for f in F]
    with ProcessPoolExecutor(5) as px: sc = list(px.map(scan, files, chunksize=100))
    bad = [p for p, h, _ in sc if isinstance(h, str)]; hits = {t.tid: [os.path.relpath(p, repo) for p, h, _ in sc if not isinstance(h, str) and t.tid in h] for t in T}
    print(f'Skydex files {len(files)}, positions parsed {sum(n for *_, n in sc)}, unreadable {len(bad)}', bad[:5])
    ev = fe.result(); print(f'alerts: {sum(e[0].startswith("OGLE") for e in ev)} OGLE, {sum(e[0].startswith("KMT") for e in ev)} KMTNet')
    A = [a for a in A if a[1] != 'error']; print(f'ATels read: {len(A)} of {NA} requested', (A[-1][:2], A[0][:2]) if A else '(NOT CHECKED)')
    print(' naming Roman:', [(a[0], a[4]) for a in A if a[3]], ' within 60":', [(a[0], a[2]) for a in A if a[2]])
    rows = []
    for t, s in zip(T, fs):
        d, e = min((f29.sep(t.ra, t.dec, e[1], e[2]), e) for e in ev)
        rows.append(dict(tid=t.tid, alert=e[0], alert_sep=round(d), simbad=s.result()[:80], vsx=fv[t.tid, 'B/vsx/vsx'].result(), gaia_var=fv[t.tid, 'I/358/varisum'].result(),
                         atel=sum(t.tid in a[2] for a in A) if A else 'not checked', skydex=', '.join(sorted(hits[t.tid])[:3]) or 'none'))
    R = pd.DataFrame(rows); print(R.to_string(index=False)); R.to_csv('out/relaxed/new11_reports.csv', index=False)
    seen = set()
    for q in ['all:"Roman Space Telescope" AND all:commissioning', 'all:"Roman" AND all:bulge AND all:microlensing', 'all:"Galactic Center" AND all:Roman AND all:transient', 'all:KMTNet AND all:2026', 'all:"Roman" AND all:"Galactic bulge" AND all:variable']:
        x = get('http://export.arxiv.org/api/query', params=dict(search_query=q, sortBy='submittedDate', sortOrder='descending', max_results=40))
        if x.startswith('error'): print('arXiv', q, x); continue
        for e in re.findall(r'<entry>.*?</entry>', x, re.S):
            i = re.search(r'<id>.*?abs/(.*?)<', e)[1]; d = re.search(r'<published>(.{10})', e)[1]
            if d >= '2026-10-07' and i not in seen: seen.add(i); print('arXiv', d, i, ' '.join(re.search(r'<title>(.*?)</title>', e, re.S)[1].split())[:120])
