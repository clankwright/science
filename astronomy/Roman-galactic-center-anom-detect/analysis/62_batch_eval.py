# Evaluate the batch forced photometry (analysis/61_batch_forced.py) per target, on the Nexus. Vectorized.
# Same filter (plans 3/5 F062/F184/F213; plans 1/2 F213): dm = target change vs its plan 3 median, zero point
# = median change of its comparison stars on that exposure, error = their MAD. Plan 4 (F106/F129/F158): change
# vs a color prediction m = a + b m184 + c m213 fit (3 sigma-clip passes) to the comparisons on that exposure.
# Centering: flux change at E/W/N/S offset apertures (2 px); ax = (dE-dW)/d0, ay = (dN-dS)/d0.
# Output: lc/vet62_exposures.parquet, lc/vet62_summary.csv.
import os, glob, numpy as np, pandas as pd
W = '/home/jovyan/work/roman_gc'; V = f'{W}/vet61'
E = pd.read_csv(f'{V}/exposures.csv')[['fs', 'plan', 'filt', 't']]
P = pd.read_parquet(f'{V}/positions.parquet'); TC = pd.read_parquet(f'{V}/target_comps.parquet')
T = pd.read_csv(f'{W}/lc/vet_targets.csv')
rows = []
for fs in E.fs:
    f = f'{V}/{fs}.parquet'
    if os.path.exists(f):
        X = pd.read_parquet(f, columns=['pid', 'flux'])
        if len(X): rows.append(X.assign(fs=fs))
F = pd.concat(rows, ignore_index=True).merge(E, on='fs')
F = F[np.isfinite(F.flux) & (F.flux > 0)].copy(); F['m'] = -2.5 * np.log10(F.flux)
print('measurements', len(F), flush=True)
B3 = F[F.plan == 3].groupby(['pid', 'filt']).agg(b=('m', 'median'), fb=('flux', 'median')).reset_index()
F = F.merge(B3, on=['pid', 'filt'], how='left'); F['d'] = F.m - F.b
# comparison map tid -> comp pid
cp = P[P.kind == 'c'][['id', 'pid']].rename(columns={'id': 'cid', 'pid': 'cpid'})
TCP = TC[['tid', 'cid']].merge(cp, on='cid')[['tid', 'cpid']]
same = ((F.filt.isin(['F062', 'F184', 'F213']) & F.plan.isin([3, 5])) | (F.plan.isin([1, 2]) & (F.filt == 'F213')))
C = F[same & F.d.notna()][['pid', 'fs', 'd']].merge(TCP, left_on='pid', right_on='cpid')
g = C.groupby(['fs', 'tid']).d
Z = pd.DataFrame({'zp': g.median(), 'nc': g.size()}).reset_index()
C = C.merge(Z[['fs', 'tid', 'zp']], on=['fs', 'tid']); C['ad'] = (C.d - C.zp).abs()
Z = Z.merge(C.groupby(['fs', 'tid']).ad.median().rename('mad').reset_index(), on=['fs', 'tid'])
Z = Z[Z.nc >= 10]; Z['err'] = 1.4826 * Z.mad
del C
# target and offset apertures
tp = P[P.kind.isin(['t0', 'tE', 'tW', 'tN', 'tS'])][['id', 'pid', 'kind']].rename(columns={'id': 'tid'})
Ft = F[same].merge(tp, on='pid')[['tid', 'kind', 'fs', 'plan', 'filt', 't', 'm', 'b', 'flux', 'fb']].merge(Z, on=['fs', 'tid'])
Ft['dF'] = Ft.flux * 10 ** (0.4 * Ft.zp) - Ft.fb
c0 = Ft[Ft.kind == 't0'].copy(); c0['dm'] = c0.m - c0.b - c0.zp
off = Ft.pivot_table(index=['tid', 'fs'], columns='kind', values='dF')
off['ax'] = (off.get('tE') - off.get('tW')) / off.t0; off['ay'] = (off.get('tN') - off.get('tS')) / off.t0
R1 = c0.merge(off[['ax', 'ay']].reset_index(), on=['tid', 'fs'], how='left')[['tid', 'fs', 'plan', 'filt', 't', 'dm', 'err', 'ax', 'ay', 'nc']]
R1['method'] = 'same'; print('same-filter rows', len(R1), flush=True)
# plan 4 colour prediction
b3w = B3.pivot(index='pid', columns='filt', values='b')[['F184', 'F213']].dropna()
F4 = F[F.plan == 4][['pid', 'fs', 'filt', 't', 'm']]
C4 = F4.merge(TCP, left_on='pid', right_on='cpid').merge(b3w, left_on='pid', right_index=True)
C4['w'] = True
for it in range(4):
    q = C4[C4.w].assign(x1=lambda d: d.F184, x2=lambda d: d.F213)
    q = q.assign(x11=q.x1 * q.x1, x22=q.x2 * q.x2, x12=q.x1 * q.x2, y1=q.m * q.x1, y2=q.m * q.x2)
    S = q.groupby(['fs', 'tid']).agg(n=('m', 'size'), sx1=('x1', 'sum'), sx2=('x2', 'sum'), sx11=('x11', 'sum'), sx22=('x22', 'sum'),
                                        sx12=('x12', 'sum'), sy=('m', 'sum'), sy1=('y1', 'sum'), sy2=('y2', 'sum'))
    S = S[S.n >= 15]
    A = np.stack([np.stack([S.n, S.sx1, S.sx2], -1), np.stack([S.sx1, S.sx11, S.sx12], -1), np.stack([S.sx2, S.sx12, S.sx22], -1)], 1).astype(float)
    y = np.stack([S.sy, S.sy1, S.sy2], -1).astype(float)
    ok = np.abs(np.linalg.det(A)) > 1e-9
    co = np.full((len(S), 3), np.nan); co[ok] = np.linalg.solve(A[ok], y[ok][..., None])[..., 0]
    K = pd.DataFrame(co, index=S.index, columns=['a', 'bb', 'cc']).reset_index()
    C4 = C4.drop(columns=[c for c in ['a', 'bb', 'cc'] if c in C4]).merge(K, on=['fs', 'tid'])
    C4['r'] = C4.m - (C4.a + C4.bb * C4.F184 + C4.cc * C4.F213)
    sg = C4.groupby(['fs', 'tid']).r.transform(lambda r: 1.4826 * np.median(np.abs(r - np.median(r))))
    C4['sg'] = sg
    if it < 3: C4['w'] = np.abs(C4.r) < 4 * C4.sg
K = C4.groupby(['fs', 'tid']).agg(a=('a', 'first'), bb=('bb', 'first'), cc=('cc', 'first'), err=('sg', 'first'), nc=('w', 'sum')).reset_index()
del C4
t0w = tp[tp.kind == 't0'][['tid', 'pid']].merge(b3w, left_on='pid', right_index=True)
T4 = F4.merge(t0w, on='pid').merge(K, on=['fs', 'tid'])
T4['dm'] = T4.m - (T4.a + T4.bb * T4.F184 + T4.cc * T4.F213)
R2 = T4.assign(plan=4, method='color', ax=np.nan, ay=np.nan)[['tid', 'fs', 'plan', 'filt', 't', 'dm', 'err', 'ax', 'ay', 'nc', 'method']]
print('plan 4 rows', len(R2), flush=True)
R = pd.concat([R1, R2], ignore_index=True); R.to_parquet(f'{W}/lc/vet62_exposures.parquet')
# summary
g = R.groupby(['tid', 'plan', 'filt'])
S = pd.DataFrame({'dm': g.dm.median(), 'n': g.size(), 'e2': g.err.apply(lambda e: np.median(e ** 2)), 'sd': g.dm.std(),
                  'ax': g.ax.median(), 'ay': g.ay.median()}).reset_index()
S['e'] = np.sqrt(S.e2 / S.n); S['key'] = 'p' + S.plan.astype(str) + '_' + S.filt
W1 = S.pivot(index='tid', columns='key', values=['dm', 'e', 'n'])
W1.columns = [k if v == 'dm' else f'{k}_{v}' for v, k in W1.columns]
s3 = S[S.plan == 3].pivot(index='tid', columns='filt', values='sd').add_prefix('p3_').add_suffix('_sd')
s5 = S[S.plan == 5].pivot(index='tid', columns='filt', values=['ax', 'ay']); s5.columns = [f'{v}_{k}' for v, k in s5.columns]
OUT = T.merge(W1.join(s3).join(s5).reset_index(), on='tid', how='left'); OUT.to_csv(f'{W}/lc/vet62_summary.csv', index=False)
print('targets evaluated', W1.shape[0], flush=True)
