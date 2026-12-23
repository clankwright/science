"""Image photometry (61, 62) of the control lists of 85 on a sample of detectors, then 65's cuts.
  jobs N [M]   N random detectors (seed 4), plus the M others with the most 'inv' targets (needs 85 targets; FIELDS=0,1,.. limits both to those fields of 82) -> out/checks/null_jobs.csv;
               per detector: Oct 19-20 F213 + F184 and the three Oct 7 dithers of each (download with 81 into out/checks/nullimg)
  more S I     add S random first-dither Oct 7 detectors for 'split' and the I Oct 19 detectors with the most 'inv' targets, each
               with the overlapping images that cover most of its control stars
  measure      apertures on the downloaded images (61's code); no flagged pixel is masked, their number is kept
  count        62 twice: once with the real dates, once with the first Oct 7 dither in the role of Oct 19 (split); then 65's cuts
  vlc          VVV 30-day scatter (as 63) of the stars that survived 'count' -> out/checks/null_vlc.csv; run count again after it
"""
import os, subprocess, sys, numpy as np, pandas as pd
from rpaths import load, src
O = 'out/checks'; N0 = f'{os.getcwd()}/out/nullw'; E0 = 'out/vet4/vet61/exposures.csv'
def dets():
    a, P, _ = load('82_null_catalogs.py').A.fp(5); s = load('82_null_catalogs.py').sample(28); q = os.environ.get('FIELDS'); return a, P, [s[int(i)] for i in q.split(',')] if q else s
def jobs(n, m=0):
    a5, P5, S = dets(); a3, P3, _ = load('82_null_catalogs.py').A.fp(3); c3 = np.array([p.mean(0) for p in P3]); c5 = np.array([p.mean(0) for p in P5]); f13 = [i for s in S for i in s['F213']]; f18 = np.array([i for s in S for i in s['F184']])
    pick = list(np.random.default_rng(4).permutation(len(f13))[:n]); how = ['random'] * n
    if m:
        T = pd.read_csv(f'{O}/null_targets.csv'); T = T[T.kind == 'inv']; q = pd.Series(np.argmin(np.hypot(*(np.array([c5[i] for i in f13])[:, None] - T[['ra', 'dec']].values).transpose(2, 0, 1)), 0)).value_counts(); x = [i for i in q.index if i not in pick][:m]; pick += x; how += ['inv'] * len(x)
    R = []
    for k, (q, h) in enumerate(zip(pick, how)):
        i = f13[q]; near = lambda c, t: np.hypot((c[:, 0] - t[0]) * .87, c[:, 1] - t[1]); b = f18[np.argmin(near(c5[f18], c5[i]))]; L = [(5, 'F213', a5.fileSetName[i]), (5, 'F184', a5.fileSetName[b])]
        for f in ('F213', 'F184'): j = np.where(a3.optical_element == f)[0]; L += [(3, f, a3.fileSetName[z]) for z in j[np.argsort(near(c3[j], c5[i]))[:3]]]
        R += [dict(p=k, tid=k, how=h, plan=x, filt=y, fs=z, d5=i) for x, y, z in L]
    pd.DataFrame(R).to_csv(f'{O}/null_jobs.csv', index=False); print(len(R), 'images', pd.DataFrame(R).fs.nunique(), 'unique')
def more(ns, ni):
    from matplotlib.path import Path; T = pd.read_csv(f'{O}/null_targets.csv'); E = pd.read_csv(E0); E = E[E.plan.isin([3, 5]) & E.filt.isin(['F213', 'F184'])].reset_index(drop=True); A = load('82_null_catalogs.py').A; J = pd.read_csv(f'{O}/null_jobs.csv'); J = J[J.how == 'random']; n = J.tid.max() + 1; R = []
    PA = [Path(np.array(p.split(), float).reshape(-1, 2)) for p in E.poly]; d1 = E.fs.str.contains('_0001_').values
    for kind, m in (('split', ns), ('inv', ni)):
        t = T[T.kind == kind]; first = ((E.plan == 3) & d1).values if kind == 'split' else (E.plan == 5).values; oth = ((E.plan == 3) & ~d1).values if kind == 'split' else (E.plan == 3).values; C = np.array([A.full_inside(p, t.ra.values, t.dec.values, 2.5) if (first | oth)[i] else np.zeros(len(t), bool) for i, p in enumerate(PA)])
        s = np.where(first & (E.filt == 'F213').values & (C.sum(1) >= 1))[0]; s = np.random.default_rng(5).permutation(s)[:m] if kind == 'split' else s[np.argsort(-C[s].sum(1), kind='stable')][:m]
        for i in s:
            left = C[i].copy(); L = [i]
            for role, f, q in ((first, 'F184', 1), (oth, 'F213', 2), (oth, 'F184', 2)):
                rem = left.copy(); k = np.where(role & (E.filt == f).values)[0]; cov = np.zeros(len(t), bool)
                for _ in range(q):
                    b = k[np.argmax((C[k] & rem).sum(1))]
                    if (C[b] & rem).any(): L.append(b); cov |= C[b]; rem &= ~C[b]
                left &= cov
            R += [dict(p=n, tid=n, how=kind, plan=E.plan[b], filt=E.filt[b], fs=E.fs[b], d5=-1, want=int(left.sum())) for b in L]; n += 1
    R = pd.DataFrame(R); print(R.groupby('how').agg(images=('fs', 'nunique'), groups=('tid', 'nunique')), R.drop_duplicates('tid').groupby('how').want.sum()); pd.concat([J, R]).to_csv(f'{O}/null_jobs.csv', index=False)
def measure():
    os.environ['MASK_AP'] = '0'; os.makedirs(f'{N0}/vet61', exist_ok=True); os.makedirs(f'{N0}/lc', exist_ok=True); J = pd.read_csv(f'{O}/null_jobs.csv'); J = J[[os.path.exists(f'{O}/nullimg/{f}_cal.asdf') for f in J.fs]]; J = J[J.tid.map(pd.read_csv(f'{O}/null_jobs.csv').groupby('tid').size()) == J.groupby('tid').fs.transform('size')]
    E = pd.read_csv(E0); E = E[E.fs.isin(J.fs)].merge(J[['fs', 'tid']].drop_duplicates('fs'), on='fs'); T = pd.read_csv(f'{O}/null_targets.csv'); from matplotlib.path import Path; import multiprocessing as mp
    B = load('61_batch_forced.py'); inside = np.zeros(len(T), bool); poly = {f: Path(np.array(p.split(), float).reshape(-1, 2)) for f, p in zip(E.fs, E.poly)}; T['det'] = -1; T['how'] = ''
    for t, g in J.groupby('tid'):                              # real, inv, scr: inside both Oct 19 images and an Oct 7 image per filter; split: inside the first and another Oct 7 dither per filter
        c = lambda pl, f: sum(B.full_inside(poly[x], T.ra.values, T.dec.values, 2.5).astype(int) for x in g[(g.plan == pl) & (g.filt == f)].fs)
        d1 = lambda f, first: sum(B.full_inside(poly[x], T.ra.values, T.dec.values, 2.5).astype(int) for x in g[(g.plan == 3) & (g.filt == f)].fs if ('_0001_' in x) == first); sp = (T.kind == 'split').values
        k = np.where(sp, (d1('F213', 1) > 0) & (d1('F184', 1) > 0) & (d1('F213', 0) > 0) & (d1('F184', 0) > 0), (c(5, 'F213') > 0) & (c(5, 'F184') > 0) & (c(3, 'F213') > 0) & (c(3, 'F184') > 0)) & ~inside & ((g.how.iloc[0] == 'random') | (T.kind == g.how.iloc[0]).values); T.loc[k, 'det'] = t; T.loc[k, 'how'] = g.how.iloc[0]; inside |= k
    T = T[inside].reset_index(drop=True); U = T.drop_duplicates(['ra', 'dec']).reset_index(drop=True); U['tid'] = np.arange(len(U)); T = T.merge(U[['ra', 'dec', 'tid']], on=['ra', 'dec']); T.to_csv(f'{O}/null_image_targets.csv', index=False); U['grp'] = 'pool'; U.to_csv(f'{N0}/lc/vet_targets.csv', index=False)
    E.drop(columns='tid').to_csv(f'{N0}/vet61/exposures.csv', index=False)
    for x in ('positions.parquet', 'target_comps.parquet'):
        if os.path.exists(f'{N0}/vet61/{x}'): os.remove(f'{N0}/vet61/{x}')
    B.V = f'{N0}/vet61'; B.T = U; C = load('82_null_catalogs.py'); B.slim = C.slim; B.load = lambda f: pd.read_parquet(f'{C.A.SL}/{f}.parquet') if os.path.exists(f'{C.A.SL}/{f}.parquet') else None   # same catalogs, already downloaded
    P = B.positions(B.exposures())
    class L:
        def cat(self, p): return open(f'{O}/nullimg/' + os.path.basename(p), 'rb').read()
    B._fs = lambda: L(); jb = []
    for e in E.itertuples():
        k = B.full_inside(poly[e.fs], P.ra.values, P.dec.values, 2.0); f = f'{N0}/vet61/{e.fs}.parquet'
        if os.path.exists(f): os.remove(f)
        jb.append((e.fs, P.pid.values[k], P.ra.values[k], P.dec.values[k], P.kind.values[k]))
    with mp.get_context('fork').Pool(3) as p: print('images measured', sum(p.map(B.measure, jb, chunksize=1)), 'of', len(jb), '; targets', T.groupby(['how', 'kind']).size().to_dict())
def evaluate(split):
    w = f'{N0}/{"split" if split else "real"}'; v = f'{w}/vet61'; os.makedirs(v, exist_ok=True); os.makedirs(f'{w}/lc', exist_ok=True); E = pd.read_csv(f'{N0}/vet61/exposures.csv'); nf = []; P = pd.read_parquet(f'{N0}/vet61/positions.parquet'); t0 = P[P.kind == 't0'].set_index('pid').id
    if split: E = E[E.plan == 3].copy(); E['plan'] = np.where(E.fs.str.split('_').str[1] == '0001', 5, 3)
    for x in ('positions.parquet', 'target_comps.parquet'): pd.read_parquet(f'{N0}/vet61/{x}').to_parquet(f'{v}/{x}')
    E.to_csv(f'{v}/exposures.csv', index=False); U = pd.read_csv(f'{N0}/lc/vet_targets.csv'); U.to_csv(f'{w}/lc/vet_targets.csv', index=False)
    for e in E.itertuples():
        X = pd.read_parquet(f'{N0}/vet61/{e.fs}.parquet')
        if e.plan == 5 and e.filt == 'F213': q = X[X.pid.isin(t0.index) & (X.nfl >= 0)]; nf.append(pd.DataFrame(dict(tid=t0[q.pid].values, nfl=q.nfl.values)))
        if e.plan == 3: X.loc[X.nfl > 0, 'flux'] = np.nan       # as published: flagged apertures dropped on Oct 7, kept and counted on Oct 19
        X.to_parquet(f'{v}/{e.fs}.parquet')
    subprocess.run([sys.executable, src('62_batch_eval.py')], check=True, env={**os.environ, 'ROMAN_GC_WORK': w}, stdout=subprocess.DEVNULL); return pd.read_csv(f'{w}/lc/vet62_summary.csv').merge(pd.concat(nf).groupby('tid').nfl.max().reset_index(), on='tid', how='left')
def count():
    T = pd.read_csv(f'{O}/null_image_targets.csv'); D = {True: evaluate(True), False: evaluate(False)}; out = []; keep = []; V = f'{O}/null_vlc.csv'; V = pd.read_csv(V) if os.path.exists(V) else pd.DataFrame(dict(v_sourceid=[], sd30=[], exc=[]))
    for (how, kind), t in T.groupby(['how', 'kind']):
        S = t.merge(D[kind == 'split'].drop(columns=['ra', 'dec', 'm213', 'dm213', 'dm184', 'n3', 'fl', 'vpct', 'v_sourceid', 'grp', 'e', 'ddm', 'kind', 'draw', 'amp', 'target', 'det', 'how'], errors='ignore'), on='tid', how='left').merge(V.drop_duplicates('v_sourceid'), on='v_sourceid', how='left'); g = lambda c: S[c] if c in S else pd.Series(np.nan, index=S.index); e = lambda c: g(c + '_e').fillna(9); a, b = g('p5_F184'), g('p5_F213'); s = -1 if kind == 'inv' else 1; K = {}
        K['measured'] = a.notna() & b.notna(); K['forced'] = K['measured'] & (b.abs() >= .25) & (np.sign(a) == s * np.sign(b)) & ((s * a - b).abs() < .05 + 3 * np.hypot(e('p5_F184'), e('p5_F213'))); K['catalog'] = (b - S.dm213).abs() < .1
        K['center'] = ~((g('ax_F213').abs() >= .3) | (g('ay_F213').abs() >= .3)); K['steady'] = ~(g('p3_F213_sd') >= .05); K['noflag'] = ~(S.nfl > 0); K['vvv'] = ~((S.sd30 >= .09) | (S.exc >= .25)); run = pd.Series(True, index=S.index); r = dict(how=how, kind=kind, detectors=t.det.nunique(), start=len(S))
        for k in K: run = run & K[k]; r[k] = int(run.sum())
        r['ge05'] = int((run & (b.abs() >= .5)).sum()); out.append(r); keep.append(S[run].assign(how=how, kind=kind))
        S[K['forced']].assign(cen=K['center']).to_csv(f'{O}/null_forced_{how}_{kind}.csv', index=False)
    print(pd.DataFrame(out).to_string()); pd.DataFrame(out).to_csv(f'{O}/null_image_counts.csv', index=False); F = pd.concat(keep); F.to_csv(f'{O}/null_image_survivors.csv', index=False); F = F[F.kind != 'real']; print(F[['how', 'kind', 'draw', 'ra', 'dec', 'm213', 'dm213', 'dm184', 'p5_F213', 'p5_F184', 'ax_F213', 'ay_F213', 'v_sourceid']].round(5).to_string())
def vlc():
    import pyvo; F = pd.read_csv(f'{O}/null_image_survivors.csv'); ids = sorted(set(F.v_sourceid[F.v_sourceid > 0].astype('int64'))); print('stars', F.tid.nunique(), 'with VIRAC2', len(ids)); L = []
    for i in range(0, len(ids), 60): L.append(pyvo.dal.TAPService('https://archive.eso.org/tap_cat').run_sync(f"select sourceid, mjdobs, mag, phot_flag, ambiguous_match from safcat.VVVX_VIRAC_V2_LC where filter='Ks' and sourceid in ({','.join(map(str, ids[i:i + 60]))})").to_table().to_pandas())
    L = pd.concat(L); L = L[(L.phot_flag == 0) & (L.ambiguous_match == 0) & np.isfinite(L.mag)]; L['bin'] = (L.mjdobs // 30).astype(int); B = L.groupby(['sourceid', 'bin']).mag.agg(['median', 'size']); B = B[B['size'] >= 3].reset_index(); g = B.groupby('sourceid')['median']
    s = g.agg(sd30='std', med='median', lo='min', hi='max').reset_index(); s['exc'] = np.maximum(s.med - s.lo, s.hi - s.med); s.rename(columns=dict(sourceid='v_sourceid'))[['v_sourceid', 'sd30', 'exc']].to_csv(f'{O}/null_vlc.csv', index=False); print(s.round(3).to_string())
if __name__ == '__main__': {'vlc': vlc, 'more': lambda: more(*map(int, sys.argv[2:])), 'jobs': lambda: jobs(*map(int, sys.argv[2:])), 'measure': measure, 'count': count}[sys.argv[1]]()
