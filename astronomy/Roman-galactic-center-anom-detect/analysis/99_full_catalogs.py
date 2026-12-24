"""VSX, VIVACE and Gaia DR3 variables within 3" of the 327 stars, one small cone each, resumable.
(VizieR list queries fail silently, so do not use them.)  Rows n >= 1000 are known variables: they must be found.
Usage: 99_full_catalogs.py vsx|vivace|gaia"""
import os, sys, time, io, requests, numpy as np, pandas as pd
from concurrent.futures import ThreadPoolExecutor
K = sys.argv[1]; T = pd.read_csv('data/full/new_strong_gray.csv')[['ra', 'dec']]
known = dict(vsx=(266.44958, -28.88444), vivace=(266.41172726, -29.04746871), gaia=(266.51750, -28.94752))
P = [(n, r.ra, r.dec) for n, r in T.iterrows()] + [(1000, *known[K])]
os.makedirs('out/full_vet/cones', exist_ok=True); c = np.cos(np.radians(28.9))
if K == 'gaia':
    def q(i):
        w = ' OR '.join(f"1=CONTAINS(POINT('ICRS',ra,dec),CIRCLE('ICRS',{a:.6f},{d:.6f},0.000834))" for _, a, d in P[i:i + 41])
        for k in range(25):
            try:
                r = requests.post('https://gea.esac.esa.int/tap-server/tap/sync', data=dict(REQUEST='doQuery', LANG='ADQL', FORMAT='csv', QUERY=f"SELECT source_id,ra,dec,phot_g_mean_mag,phot_variable_flag FROM gaiadr3.gaia_source WHERE {w}"), timeout=170)
                if r.text.startswith('source_id'): return pd.read_csv(io.StringIO(r.text))
                print(i, r.status_code, flush=True); time.sleep(15)
            except Exception as e: print(i, repr(e)[:90], flush=True)
        print('FAILED', i)
    with ThreadPoolExecutor(2) as x: G = pd.concat(x.map(q, range(0, len(P), 41)))
    R = []
    for n, a, d in P:
        s = np.hypot((G.ra - a) * c, G.dec - d) * 3600; h = G[(s < 1)].assign(sep=s[s < 1])
        R.append(dict(n=n, ngaia=len(h), gaia_var=bool((h.phot_variable_flag == 'VARIABLE').any()), G=h.sort_values('sep').phot_g_mean_mag.iloc[0] if len(h) else np.nan))
    R = pd.DataFrame(R); R.to_csv('out/full_vet/cat_gaia.csv', index=False); print(R[R.gaia_var].to_string(), (R.ngaia > 0).sum())
else:
    src = dict(vsx='B/vsx/vsx', vivace='J/MNRAS/509/2566')[K]
    def get(a):
        n, ra, de = a; p = f'out/full_vet/cones/star_{K}_{n}.tsv'
        for k in range(4):
            if os.path.exists(p): return
            try:
                r = requests.get('https://vizier.cfa.harvard.edu/viz-bin/asu-tsv', params={'-source': src, '-c': f'{ra:.6f} {de:+.6f}', '-c.rs': '3', '-out.add': '_r'}, timeout=60)
                if r.status_code == 200 and 'rs=3' in r.text and 'Error=' not in r.text: open(p, 'w').write(r.text); return
                print(n, r.status_code, repr(r.text[-150:]), flush=True)
            except Exception as e: print(n, repr(e)[:90], flush=True)
            time.sleep(2)
        print('FAILED', n, flush=True)
    with ThreadPoolExecutor(5) as x: list(x.map(get, P))
    print('done', sum(os.path.exists(f'out/full_vet/cones/star_{K}_{n}.tsv') for n, _, _ in P), 'of', len(P))
