# Evaluate the batch forced photometry (analysis/61_batch_forced.py) per target, on the Nexus.
# Per target and exposure: magnitude change relative to the plan 3 median in the same filter, zero point
# from the target's comparison stars (median), error from their scatter (MAD). Plan 4 (F106/F129/F158):
# change from a color prediction (m_p4 = a + b m_F184 + c m_F213, fit to the comparisons' plan 3 medians).
# Plans 1-2: F213 same filter vs plan 3. Centering: change in flux at the 4 offset apertures; asymmetry
# (E-W, N-S) / center. Output: lc/vet62_exposures.parquet (per exposure), lc/vet62_summary.csv (per target).
import os, glob, numpy as np, pandas as pd
W = '/home/jovyan/work/roman_gc'; V = f'{W}/vet61'
E = pd.read_csv(f'{V}/exposures.csv'); P = pd.read_parquet(f'{V}/positions.parquet')
TC = pd.read_parquet(f'{V}/target_comps.parquet'); T = pd.read_csv(f'{W}/lc/vet_targets.csv')
cpid = dict(zip(P[P.kind == 'c'].id, P[P.kind == 'c'].pid))
tpid = {k: dict(zip(P[P.kind == k].id, P[P.kind == k].pid)) for k in ['t0', 'tE', 'tW', 'tN', 'tS']}
comps = TC.groupby('tid').cid.apply(lambda s: np.array([cpid[c] for c in s]))

rows = []
for e in E.itertuples():
    f = f'{V}/{e.fs}.parquet'
    if not os.path.exists(f): continue
    X = pd.read_parquet(f)
    if len(X): rows.append(X.assign(fs=e.fs, plan=e.plan, filt=e.filt, t=e.t))
F = pd.concat(rows, ignore_index=True)
F = F[np.isfinite(F.flux) & (F.flux > 0)]
print('measurements', len(F), 'exposures', F.fs.nunique(), flush=True)
F['m'] = -2.5 * np.log10(F.flux)
# plan 3 median magnitude per position and filter
B3 = F[F.plan == 3].groupby(['pid', 'filt']).m.median()
FL3 = F[F.plan == 3].groupby(['pid', 'filt']).flux.median()
G = {fs: g.set_index('pid') for fs, g in F.groupby('fs')}
ef = E.set_index('fs')
T0 = set(tpid['t0'].values()); TFS = F[F.pid.isin(T0)].groupby('pid').fs.unique()

out = []; summ = []
for ti in T.tid:
    if ti not in comps.index: continue
    cp = comps[ti]; p0 = tpid['t0'][ti]
    res = []
    if p0 not in TFS.index: continue
    for fs in TFS[p0]:
        g = G[fs]
        pl, fi, t = ef.plan[fs], ef.filt[fs], ef.t[fs]
        c = g.index.intersection(cp)
        if len(c) < 10: continue
        if fi in ('F062', 'F184', 'F213') and pl in (3, 5) or (pl in (1, 2) and fi == 'F213'):
            if (p0, fi) not in B3.index: continue
            b = B3.reindex([(q, fi) for q in c]).values
            d = g.m.reindex(c).values - b; ok = np.isfinite(d)
            if ok.sum() < 10: continue
            zp = np.median(d[ok]); err = 1.4826 * np.median(np.abs(d[ok] - zp))
            dm = g.m[p0] - B3[(p0, fi)] - zp
            # centering: flux change at offsets, relative to centre change (flux units, zero point applied)
            s = 10 ** (0.4 * zp)
            dF = {}
            for k in ['t0', 'tE', 'tW', 'tN', 'tS']:
                q = tpid[k][ti]
                dF[k] = g.flux[q] * s - FL3[(q, fi)] if (q in g.index and (q, fi) in FL3.index) else np.nan
            ax = (dF['tE'] - dF['tW']) / dF['t0'] if dF['t0'] else np.nan
            ay = (dF['tN'] - dF['tS']) / dF['t0'] if dF['t0'] else np.nan
            res.append(dict(tid=ti, fs=fs, plan=pl, filt=fi, t=t, method='same', dm=dm, err=err, ax=ax, ay=ay, ncomp=ok.sum()))
        elif pl == 4:
            need = [(q, 'F184') in B3.index and (q, 'F213') in B3.index for q in c]
            c = c[np.array(need)]
            if len(c) < 15 or (p0, 'F184') not in B3.index or (p0, 'F213') not in B3.index: continue
            X = np.c_[np.ones(len(c)), B3.reindex([(q, 'F184') for q in c]).values, B3.reindex([(q, 'F213') for q in c]).values]
            y = g.m.reindex(c).values; ok = np.isfinite(y) & np.isfinite(X).all(1)
            if ok.sum() < 15: continue
            w = ok.copy()
            for _ in range(3):
                co, *_ = np.linalg.lstsq(X[w], y[w], rcond=None); r = y - X @ co
                sg = 1.4826 * np.median(np.abs(r[ok] - np.median(r[ok]))); w = ok & (np.abs(r) < 4 * sg)
            dm = g.m[p0] - np.r_[1, B3[(p0, 'F184')], B3[(p0, 'F213')]] @ co
            res.append(dict(tid=ti, fs=fs, plan=4, filt=fi, t=t, method='color', dm=dm, err=sg, ax=np.nan, ay=np.nan, ncomp=ok.sum()))
    if not res: continue
    R = pd.DataFrame(res); out.append(R)
    s = dict(tid=ti)
    for pl in (1, 2, 3, 4, 5):
        for fi in R[R.plan == pl].filt.unique():
            k = (R.plan == pl) & (R.filt == fi)
            s[f'p{pl}_{fi}'] = R.dm[k].median(); s[f'p{pl}_{fi}_e'] = np.sqrt(np.median(R.err[k] ** 2) / k.sum()); s[f'p{pl}_{fi}_n'] = int(k.sum())
            if pl == 3: s[f'p3_{fi}_sd'] = R.dm[k].std() if k.sum() > 1 else np.nan
            if pl == 5: s[f'ax_{fi}'] = R.ax[k].median(); s[f'ay_{fi}'] = R.ay[k].median()
    summ.append(s)
pd.concat(out, ignore_index=True).to_parquet(f'{W}/lc/vet62_exposures.parquet')
S = T.merge(pd.DataFrame(summ), on='tid', how='left'); S.to_csv(f'{W}/lc/vet62_summary.csv', index=False)
print('targets evaluated', len(summ), flush=True)
