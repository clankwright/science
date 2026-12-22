"""VVV/VVVX Ks cutouts (0.0085 deg radius, 2010-2019) at the strongest new relaxed-pool stars: ESO archive ObsCore +
SODA cutout service (about 1 min per cutout while the archive stages the file, so 6 at a time). For each star the
deepest NIMG pawprints, at most one per 60-day bin, so the images sample different seasons. Restartable.
Output: out/relaxed/vsa/<tid>_<dp_id>.fits. Usage: 70_vvv_cutouts.py [NIMG=6] [tids]
"""
import os, sys, time, requests, pyvo, pandas as pd
from concurrent.futures import ThreadPoolExecutor
D = 'out/relaxed/vsa'; os.makedirs(D, exist_ok=True); NIMG = int(sys.argv[1]) if len(sys.argv) > 1 else 6
L = pd.read_csv('out/relaxed/vet_shortlist_pool.csv'); L = L[L.known.isna() & (L.p5_F213.abs() >= 0.5)].sort_values('m213')
if len(sys.argv) > 2: L = L[L.tid.isin([int(x) for x in sys.argv[2].split(',')])]

def listing(t):
    s = pyvo.dal.TAPService('https://archive.eso.org/tap_obs')
    q = ("select dp_id,t_min,abmaglim from ivoa.ObsCore where obs_collection in ('VVV','VVVX') and dataproduct_type='image' and filter='Ks' and dataproduct_subtype='pawprint' "
                   f"and 1=contains(point('',{t.ra},{t.dec}),s_region)")
    for k in range(4):
        try: r = s.run_sync(q).to_table().to_pandas(); break
        except Exception:
            if k == 3: raise
            time.sleep(4)
    r['bin'] = (r.t_min // 60).astype(int); return r.sort_values('abmaglim', ascending=False).drop_duplicates('bin').head(NIMG).assign(tid=t.tid, ra=t.ra, dec=t.dec, nall=len(r))

def get(r):
    p = f"{D}/{r.tid}_{r.dp_id.replace(':', '')}.fits"
    if os.path.exists(p): return True
    for _ in range(2):
        try:
            b = requests.get('https://dataportal.eso.org/dataPortal/soda/sync', params=dict(ID=f'ivo://eso.org/ID?{r.dp_id}', CIRCLE=f'{r.ra} {r.dec} 0.0085'), timeout=300).content
            if b[:6] == b'SIMPLE' or b[:2] == b'\x1f\x8b':
                open(p + '.tmp', 'wb').write(b); os.replace(p + '.tmp', p); print('ok', r.tid, r.dp_id, flush=True); return True
        except requests.RequestException: pass
    print('failed', r.tid, r.dp_id, flush=True); return False

if __name__ == '__main__':
    with ThreadPoolExecutor(2) as ex: Q = pd.concat(ex.map(listing, L.itertuples()))
    print(Q.groupby('tid').agg(n=('dp_id', 'size'), of=('nall', 'first'), first=('t_min', 'min'), last=('t_min', 'max'), depth=('abmaglim', 'median')).round(1), flush=True)
    Q['k'] = Q.groupby('tid').cumcount(); Q = Q.sort_values(['k', 'tid']); Q.to_csv(f'{D}/list_eso.csv', index=False)      # one image per star first
    with ThreadPoolExecutor(6) as ex: n = sum(ex.map(get, Q.itertuples()))
    print('cutouts', n, 'of', len(Q))
