"""Vet the four brightening stars that the VVV cut of the second search dropped (76_pool_tables.py targets).
Star 2 has flagged pixels on Oct 7: measure plan 3 with MASK_AP=0 for it.
Stages: targets   lc/vet_targets.csv for 61, 62 and 68 (use a separate ROMAN_GC_WORK, tids 0-3)
        vvv       VIRAC2 Ks light curves 2010-2019: level, scatter of 30-day medians, largest excursion
        reports   OGLE/KMTNet 2026, SIMBAD, VSX, Gaia DR3 variability, Skydex clone (argv[2]), as in 72 (no ATel)
        fit       point-lens fits with free baseline and with the VVV level, as in 73
Usage: python analysis/80_dropped_four.py STAGE [SKYDEX_REPO]
"""
import multiprocessing as mp, os, sys, numpy as np, pandas as pd
from concurrent.futures import ThreadPoolExecutor, ProcessPoolExecutor
from scipy.spatial import cKDTree
from rpaths import W, load
S = [(265.38028, -29.40392), (265.67063, -29.48275), (266.81142, -29.04987), (267.94378, -28.76132)]
xy = lambda r, d: np.c_[np.asarray(r) * np.cos(np.radians(-29)) * 3600, np.asarray(d) * 3600]
P = pd.read_parquet('data/selection_inputs/pool_vvv.parquet')
T = P.iloc[cKDTree(xy(P.ra, P.dec)).query(xy(*zip(*S)))[1]].reset_index(drop=True); T['tid'] = range(4); T['grp'] = 'pool'
O = 'out/vet4'; os.makedirs(O, exist_ok=True); pd.set_option('display.width', 220)

def vvv():
    import pyvo
    s = pyvo.dal.TAPService('https://archive.eso.org/tap_cat')
    L = s.run_sync(f"select sourceid, mjdobs, mag, emag, phot_flag, ambiguous_match from safcat.VVVX_VIRAC_V2_LC where filter='Ks' and sourceid in ({','.join(str(int(i)) for i in T.v_sourceid)})").to_table().to_pandas()
    L.to_csv(f'{O}/virac_lc.csv', index=False); L = L[(L.phot_flag == 0) & (L.ambiguous_match == 0) & np.isfinite(L.mag)]
    for t in T.itertuples():
        X = L[L.sourceid == int(t.v_sourceid)]; b = X.groupby((X.mjdobs // 30).astype(int)).mag.agg(['median', 'size']); b = b[b['size'] >= 3]['median']
        yr = X.groupby((1858.88 + X.mjdobs / 365.25).astype(int)).mag.median().round(2).to_dict()
        print(t.tid, f'Ks {t.v_phot_ks_mean_mag:.2f} n {len(X)} median {X.mag.median():.2f} sd30 {b.std():.3f} bins {len(b)} brightest/faintest bin {(b - b.median()).min():+.2f} {(b - b.median()).max():+.2f}; F213 Oct 7 - Ks {t.m213 - t.dm213 - t.v_phot_ks_mean_mag:.2f}', yr)

def reports():
    m = load('72_new11_reports.py'); m.RA, m.DE, m.TID = T.ra.values, T.dec.values, T.tid.values; repo = sys.argv[2]
    files = [os.path.join(r, f) for r, _, F in os.walk(repo) if '/.git' not in r for f in F]
    with ProcessPoolExecutor(4, mp_context=mp.get_context('fork')) as px: sc = list(px.map(m.scan, files, chunksize=100))
    with ThreadPoolExecutor(8) as ex:
        fe = ex.submit(m.f29.events); fs = [ex.submit(m.simbad, t) for t in T.itertuples()]; fv = [[ex.submit(m.viz, (t, c)) for c in ('B/vsx/vsx', 'I/358/varisum')] for t in T.itertuples()]
        ev = fe.result(); print('alerts', len(ev), 'Skydex files', len(files), 'unreadable', sum(isinstance(h, str) for _, h, _ in sc))
        for i, t in enumerate(T.itertuples()):
            d, e = min((m.f29.sep(t.ra, t.dec, e[1], e[2]), e) for e in ev)
            print(t.tid, 'nearest alert', e[0], round(d), '" simbad', fs[i].result()[:80], '| vsx, gaia var', [f.result() for f in fv[i]], '| skydex', [os.path.relpath(p, repo) for p, h, _ in sc if not isinstance(h, str) and t.tid in h][:3] or 'none')

def fit():
    m = load('73_new11_fit.py'); E = pd.read_parquet(f'{W}/lc/vet62_exposures.parquet'); E = E[E.plan >= 3]
    X = E.groupby(['tid', 'plan', 'filt']).agg(t=('t', 'mean'), dm=('dm', 'mean'), n=('dm', 'size'), err=('err', 'median'), ax=('ax', 'median'), ay=('ay', 'median')).reset_index(); print(X.round(3).to_string())
    Q = X[X.filt.isin(['F184', 'F213', 'F158'])].reset_index(drop=True); Q['e'] = np.maximum(Q.err / np.sqrt(Q.n), 0.01)
    for i in Q.index[Q.plan == 4]:      # Oct 12: color-term correction of 73
        a = Q.loc[i]; b = X[(X.tid == a.tid) & (X.filt == 'F129')]
        if len(b): b = b.iloc[0]; c = 0.355 * (b.dm - a.dm); eb = min(b.err / np.sqrt(b.n), .3); Q.loc[i, ['dm', 'e']] = a.dm - c, np.sqrt(.04 ** 2 + (.3 * c) ** 2 + (1.355 * a.err / np.sqrt(a.n)) ** 2 + (.355 * eb) ** 2)
    m.P = Q; m.AP = pd.DataFrame({3: T.m213 - T.dm213}); m.VIR = T.v_phot_ks_mean_mag.to_dict()
    o = pd.read_csv('out/relaxed/new_ks_offset.csv'); m.OFF = pd.DataFrame(dict(off=o.off.median(), sd=0.1), index=range(4)); print('F213 - Ks offset', round(o.off.median(), 3), 'range', o.off.min().round(3), o.off.max().round(3))
    R = pd.DataFrame([m.fit(t)[0] for t in sorted(Q.tid.unique())]); R.to_csv(f'{O}/fits.csv', index=False); print(R.round(3).T.to_string())

if __name__ == '__main__':
    if sys.argv[1] == 'targets': os.makedirs(f'{W}/lc', exist_ok=True); T[['ra', 'dec', 'm213', 'dm213', 'dm184', 'tid', 'grp']].to_csv(f'{W}/lc/vet_targets.csv', index=False)
    else: globals()[sys.argv[1]]()
