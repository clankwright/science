"""Vet the strong new gray stars of the full-pixel search (data/full/new_strong_gray.csv): VVV history and prior reports.
Every part caches its answers in out/full_vet and can be rerun. ATel is not queried.
Usage: python 98_full_vet.py vvv | lc | cat vsx|gaia|vivace|simbad | alerts | skydex REPO"""
import importlib.util, json, os, re, sys, time, numpy as np, pandas as pd, requests
from concurrent.futures import ThreadPoolExecutor
O = 'out/full_vet'; os.makedirs(O, exist_ok=True); T = pd.read_csv('data/full/new_strong_gray.csv'); T['n'] = T.index
sp = importlib.util.spec_from_file_location('f29', 'analysis/29_ml_followup.py'); f29 = importlib.util.module_from_spec(sp); sp.loader.exec_module(f29); W = sys.argv[1]
def retry(f, k=4):
    for i in range(k):
        try: return f()
        except Exception as x:
            if i == k - 1: raise
            time.sleep(4 * (i + 1))
if W in ('vvv', 'lc'):
    import pyvo; s = pyvo.dal.TAPService('https://archive.eso.org/tap_cat')
if W == 'vvv':                                                       # all VIRAC2 sources within 1.5" (neighbors matter: VVV pixels are 0.34")
    def q(i):
        X = T.iloc[i:i + 30]; w = ' or '.join(f"1=contains(point('',ra,de),circle('',{r:.6f},{d:.6f},0.000417))" for r, d in zip(X.ra, X.dec)); p = f'{O}/vvv_{i:04d}.csv'
        if not os.path.exists(p): retry(lambda: s.run_sync(f"select sourceid, ra, de, phot_ks_mean_mag, phot_ks_std_mag, ks_n_det, ks_n_amb from safcat.VVVX_VIRAC_V2_SOURCES where {w}").to_table().to_pandas()).to_csv(p, index=False)
        return pd.read_csv(p)
    with ThreadPoolExecutor(4) as x: V = pd.concat(list(x.map(q, range(0, len(T), 30)))).drop_duplicates('sourceid')
    V.to_csv(f'{O}/vvv.csv', index=False); print('VIRAC2 sources within 1.5":', len(V))
elif W == 'lc':
    V = pd.read_csv(f'{O}/vvv.csv'); from scipy.spatial import cKDTree; c = np.cos(np.radians(28.9)); d, j = cKDTree(np.c_[V.ra * c, V.de] * 3600).query(np.c_[T.ra * c, T.dec] * 3600); ids = V.sourceid.values[j[d < .4]]; ids = sorted(set(ids.astype('int64')))
    def q(i):
        p = f'{O}/lc_{i:04d}.parquet'
        if not os.path.exists(p): retry(lambda: s.run_sync(f"select sourceid, mjdobs, mag, emag, phot_flag, ambiguous_match from safcat.VVVX_VIRAC_V2_LC where filter='Ks' and sourceid in ({','.join(map(str, ids[i:i + 20]))})").to_table().to_pandas()).to_parquet(p)
        return pd.read_parquet(p)
    with ThreadPoolExecutor(4) as x: L = pd.concat(list(x.map(q, range(0, len(ids), 20))))
    L.to_parquet(f'{O}/lc.parquet'); print('stars with a VVV match within 0.4":', len(ids), '; points', len(L), 'stars', L.sourceid.nunique())
elif W == 'cat':
    k = sys.argv[2]; src = dict(vsx='B/vsx/vsx', gaia='I/358/varisum', vivace='J/MNRAS/509/2566'); from scipy.spatial import cKDTree; c = np.cos(np.radians(28.9)); tr = cKDTree(np.c_[T.ra * c, T.dec] * 3600)
    def q(i):                                                          # 40 positions per request
        p = f'{O}/cat_{k}_{i:04d}.tsv'; X = T.iloc[i:i + 40]
        if not os.path.exists(p):
            if k == 'simbad': w = ' OR '.join(f"CONTAINS(POINT('ICRS',ra,dec),CIRCLE('ICRS',{r},{d},0.00084))=1" for r, d in zip(X.ra, X.dec)); f = lambda: requests.post(f29.SIMBAD_TAP, data={'request': 'doQuery', 'lang': 'adql', 'format': 'tsv', 'query': f'SELECT main_id, otype, ra, dec FROM basic WHERE {w}'}, timeout=80)
            else: f = lambda: requests.post(f29.VIZIER, data={'-source': src[k], '-c': '<<;' + ';'.join(f'{r:.6f} {d:.6f}' for r, d in zip(X.ra, X.dec)), '-c.rs': '3', '-out.max': '500', '-out.add': '_RAJ,_DEJ', '-out': '*'}, timeout=80)
            def g(): r = f(); r.raise_for_status(); assert r.text.startswith('main_id' if k == 'simbad' else '#') and '**** ' not in r.text, r.text[:200]; return r.text
            t = retry(g); open(p, 'w').write(t)
        return [l.split('\t') for l in open(p).read().splitlines() if l.strip() and not l.startswith('#')]
    with ThreadPoolExecutor(3) as x: B = list(x.map(q, range(0, len(T), 40)))
    o = []
    for t in B:
        if not t: continue
        h = [z.strip() for z in t[0]]; ir, idd = (h.index('ra'), h.index('dec')) if k == 'simbad' else (h.index('_RAJ2000'), h.index('_DEJ2000')) if '_RAJ2000' in h else (next(i for i, z in enumerate(h) if z.startswith('_RA')), next(i for i, z in enumerate(h) if z.startswith('_DE')))
        for l in t[1:]:
            try: r, d = float(l[ir]), float(l[idd])
            except (ValueError, IndexError): continue
            ds, j = tr.query([r * c * 3600, d * 3600]); o.append(dict(n=int(j), sep=round(ds, 2), row=' | '.join(z.strip() for z in l if z.strip())[:220]))
    M = pd.DataFrame(o, columns=['n', 'sep', 'row']).drop_duplicates(); M.to_csv(f'{O}/cat_{k}.csv', index=False); print(k, 'batches', len(B), 'rows', len(M), 'stars within 1"', M[M.sep < 1].n.nunique(), 'within 3"', M.n.nunique()); print(M.sort_values('sep').head(5).to_string())
elif W == 'alerts':
    ev = f29.events(); print('alerts', sum(e[0].startswith('OGLE') for e in ev), 'OGLE,', sum(not e[0].startswith('OGLE') for e in ev), 'KMTNet'); E = pd.DataFrame(ev, columns=['name', 'ra', 'dec', 'a', 'b']); E.to_csv(f'{O}/events.csv', index=False); o = []
    for r in T.itertuples(): s_ = np.hypot((E.ra - r.ra) * np.cos(np.radians(r.dec)), E.dec - r.dec) * 3600; i = int(s_.idxmin()); o.append(dict(n=r.n, alert=E.name[i], alert_sep=round(s_[i], 1)))
    a = pd.DataFrame(o); a.to_csv(f'{O}/alerts.csv', index=False); print(a.sort_values('alert_sep').head(6).to_string())
elif W == 'skydex':
    from scipy.spatial import cKDTree; num = re.compile(r'(26[4-9]\.\d{3,}|27[01]\.\d{3,})[,\s"\']+(-(?:2[6-9]|3[0-2])\.\d{3,})'); jn = re.compile(r'J(17|18)(\d{2})(\d{2}(?:\.\d+)?)-(\d{2})(\d{2})(\d{2}(?:\.\d+)?)'); c = np.cos(np.radians(28.9)); tr = cKDTree(np.c_[T.ra * c, T.dec] * 3600); H = {}; nf = skip = 0
    for root, _, fs in os.walk(sys.argv[2]):
        if '/.git' in root: continue
        for f in fs:
            p = os.path.join(root, f)
            if os.path.getsize(p) > 50e6: skip += 1; continue
            t = open(p, errors='ignore').read(); nf += 1; P = [(float(a), float(b)) for a, b in num.findall(t)] + [(15 * (int(a) + int(b) / 60 + float(g) / 3600), -(int(d) + int(e) / 60 + float(h) / 3600)) for a, b, g, d, e, h in jn.findall(t)]
            if P:
                q = np.array(P); d, j = tr.query(np.c_[q[:, 0] * c, q[:, 1]] * 3600)
                for a, b in zip(d, j):
                    if a < 1.5: H.setdefault(int(b), {}); k = os.path.relpath(p, sys.argv[2]); H[int(b)][k] = round(min(a, H[int(b)].get(k, 9)), 2)
    json.dump(H, open(f'{O}/skydex.json', 'w')); print('files', nf, 'too big', skip, '; stars with a position match', len(H)); print({k: list(v)[:3] for k, v in list(H.items())[:12]})
