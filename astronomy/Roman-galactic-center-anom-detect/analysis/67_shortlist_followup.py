"""Prior-report checks for the strongest new short-list stars (|dm213| >= 0.5, not Skydex controls).
1. Nearest 2026 OGLE EWS / KMTNet alerts (analysis/29_ml_followup.events).
2. SIMBAD within 5.4" and VSX / Gaia DR3 variability within 2" (CfA / Harvard mirrors).
3. Skydex repo (local clone, path argv[1]): every text file scanned for decimal RA/Dec pairs and J-names within 3".
Usage: .venv/bin/python analysis/67_shortlist_followup.py SKYDEX_REPO
"""
import os, re, sys, math, importlib.util, requests, pandas as pd
spec = importlib.util.spec_from_file_location('f29', 'analysis/29_ml_followup.py'); f29 = importlib.util.module_from_spec(spec); spec.loader.exec_module(f29)
L = pd.read_csv('out/relaxed/vet_shortlist_pool.csv'); L = L[(L.known.isna() | (L.known == '')) & (L.p5_F213.abs() >= 0.5)]
T = list(L[['tid', 'ra', 'dec', 'p5_F213']].itertuples(index=False))
print('stars', len(T))
ev = f29.events(); print(f'alerts: {sum(e[0].startswith("OGLE") for e in ev)} OGLE, {sum(not e[0].startswith("OGLE") for e in ev)} KMTNet')
rows = []
for t in T:
    d, e = min((f29.sep(t.ra, t.dec, e[1], e[2]), e) for e in ev)
    q = f"SELECT main_id, otype FROM basic WHERE CONTAINS(POINT('ICRS',ra,dec),CIRCLE('ICRS',{t.ra},{t.dec},0.0015))=1"
    try:
        s = requests.get(f29.SIMBAD_TAP, params={'request': 'doQuery', 'lang': 'adql', 'format': 'tsv', 'query': q}, timeout=60).text.strip().splitlines()[1:]
    except Exception as x: s = [f'error {type(x).__name__}']
    viz = {}
    for cat in ['B/vsx/vsx', 'I/358/varisum']:
        try:
            r = requests.get(f29.VIZIER, params={'-source': cat, '-c': f'{t.ra} {t.dec}', '-c.rs': 2}, timeout=120).text
            viz[cat] = sum(1 for l in r.splitlines() if l and not l.startswith('#') and re.match(r'^\s*\d', l))
        except Exception as x: viz[cat] = f'error {type(x).__name__}'
    rows.append(dict(tid=t.tid, ra=t.ra, dec=t.dec, dm=round(t.p5_F213, 2), alert=e[0], alert_sep=round(d), simbad='; '.join(s)[:80], vsx=viz['B/vsx/vsx'], gaia_var=viz['I/358/varisum']))
# Skydex repo scan
repo = sys.argv[1]; hits = {t.tid: [] for t in T}
num = re.compile(r'(2[6-7]\d\.\d{3,})[,\s"\']+(-[23]\d\.\d{3,})')
jn = re.compile(r'J(\d{2})(\d{2})(\d{2}(?:\.\d+)?)([+-])(\d{2})(\d{2})(\d{2}(?:\.\d+)?)')
nf = 0
for root, _, files in os.walk(repo):
    if '/.git' in root: continue
    for f in files:
        p = os.path.join(root, f)
        if os.path.getsize(p) > 50e6: continue
        try: s = open(p, errors='ignore').read()
        except Exception: continue
        nf += 1; pts = [(float(a), float(b)) for a, b in num.findall(s)]
        for m in jn.findall(s):
            ra = 15 * (int(m[0]) + int(m[1]) / 60 + float(m[2]) / 3600); de = (1 if m[3] == '+' else -1) * (int(m[4]) + int(m[5]) / 60 + float(m[6]) / 3600)
            pts.append((ra, de))
        for t in T:
            if any(abs(a - t.ra) < 0.002 and abs(b - t.dec) < 0.002 and f29.sep(t.ra, t.dec, a, b) < 3 for a, b in pts): hits[t.tid].append(os.path.relpath(p, repo))
R = pd.DataFrame(rows); R['skydex'] = [', '.join(sorted(set(hits[t]))[:3]) for t in R.tid]
print('skydex files scanned', nf); pd.set_option('display.width', 250); print(R.to_string(index=False))
R.to_csv('out/relaxed/shortlist_followup.csv', index=False)
