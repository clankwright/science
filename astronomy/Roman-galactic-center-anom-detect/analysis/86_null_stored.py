"""Controls at the image-photometry stage from the stored forced photometry of all 6,222 vetting targets (out/relaxed), no downloads.
  real    65's cuts as published
  split   Oct 7 only: one exposure per filter plays Oct 19, the median of the others is the baseline (all choices averaged)
  inv     Oct 19 change, F184 must have the opposite sign and the same size
  scr     F184 change (with its error) from another target within 0.5 mag (200 draws)
Limits: the targets were chosen because they changed between Oct 7 and Oct 19 in the catalogs, and the per-exposure table has no flagged-pixel
count for Oct 7, so split has no noflag cut. 'catalog' is not applied to split (there is no split catalog change for these stars).
"""
import numpy as np, pandas as pd
S = pd.read_csv('out/relaxed/vet62_summary.csv'); S = S[S.grp == 'pool']; R = pd.read_parquet('out/relaxed/vet62_exposures.parquet'); R = R[R.tid.isin(S.tid)]
V = pd.read_csv('out/relaxed/vet_targets_vlc.csv')[['tid', 'sd30', 'exc']]; S = S.merge(V, on='tid', how='left').merge(pd.read_csv('out/relaxed/vet_p5_nfl.csv'), on='tid', how='left'); e = lambda c: S[c + '_e'].fillna(9)
vvv = ~((S.sd30 >= .09) | (S.exc >= .25))
def chain(a, b, ea, eb, inv=False, big=.25):
    s = -1 if inv else 1; hi, lo = np.maximum(0, b), np.minimum(0, b); wm = S.p5_F062.notna() & (e('p5_F062') < .05); K = {}
    K['forced'] = a.notna() & b.notna() & (b.abs() >= big) & (np.sign(a) == s * np.sign(b)) & ((s * a - b).abs() < .05 + 3 * np.hypot(ea, eb)); K['catalog'] = (b - S.dm213).abs() < .1
    K['f062'] = ~wm | ((S.p5_F062 - b).abs() < .15 + 3 * np.hypot(e('p5_F062'), eb)); K['center'] = ~((S.ax_F213.abs() >= .3) | (S.ay_F213.abs() >= .3)); K['steady'] = ~(S.p3_F213_sd >= .05)
    K['oct12'] = S.p4_F158.isna() | (S.p4_F158 < hi + .05 + 3 * e('p4_F158')); q = pd.Series(True, index=S.index)
    for c in ('p1_F213', 'p2_F213'): q &= S[c].isna() | (S[c] > lo - .1 - 3 * e(c))
    K['sept'] = q; K['noflag'] = ~(S.nfl > 0); K['vvv'] = vvv; run = pd.Series(True, index=S.index); o = {'start': len(S), 'measured': int((a.notna() & b.notna()).sum())}
    for k in K: run = run & K[k]; o[k] = int(run.sum())
    o['ge05'] = int((run & (b.abs() >= .5)).sum()); return o, run
out = {'real': chain(S.p5_F184, S.p5_F213, e('p5_F184'), e('p5_F213'))[0]}; out['inv'], ri = chain(S.p5_F184, S.p5_F213, e('p5_F184'), e('p5_F213'), True)
rng = np.random.default_rng(3); L = []; ok = np.where(S.p5_F184.notna() & S.p5_F213.notna())[0]; b = np.floor(S.m213.values[ok] * 2)
for _ in range(200):
    p = ok.copy()
    for v in np.unique(b): k = np.where(b == v)[0]; p[k] = ok[rng.permutation(k)]
    a, ea = S.p5_F184.copy(), S.p5_F184_e.copy(); a.iloc[ok] = S.p5_F184.values[p]; ea.iloc[ok] = S.p5_F184_e.values[p]; L.append(chain(a, S.p5_F213, ea.fillna(9), e('p5_F213'))[0])
out['scr'] = pd.DataFrame(L).mean().round(2).to_dict()
Q = R[(R.plan == 3) & R.filt.isin(['F213', 'F184'])].sort_values('t'); Q['k'] = Q.groupby(['tid', 'filt']).cumcount(); Q['n'] = Q.groupby(['tid', 'filt']).k.transform('size'); Q = Q[Q.n >= 2]; rows = []
W = {f: {t: g for t, g in q.groupby('tid')} for f, q in Q.groupby('filt')}; vt = dict(zip(S.tid, vvv))
for t in W['F213'].keys() & W['F184'].keys():
    A, B = W['F184'][t], W['F213'][t]
    for k in range(min(len(A), len(B))):
        r = [t, vt[t]]
        for X in (A, B): o = np.arange(len(X)) != k; r += [X.dm.values[k] - np.median(X.dm.values[o]), np.hypot(X.err.values[k], np.median(X.err.values[o]) / np.sqrt(o.sum())), X.dm.values[o].std(ddof=1) if o.sum() > 1 else 0, X.ax.values[k], X.ay.values[k]]
        rows.append(r)
N = pd.DataFrame(rows, columns='tid vvv a ea sa xa ya b eb sb ax ay'.split()); f = (N.b.abs() >= .25) & (np.sign(N.a) == np.sign(N.b)) & ((N.a - N.b).abs() < .05 + 3 * np.hypot(N.ea, N.eb)); st = f & ~((N.ax.abs() >= .3) | (N.ay.abs() >= .3)); sd = st & ~(N.sb >= .05); vv = sd & N.vvv
out['split'] = dict(start=N.tid.nunique(), measured=len(N), forced=int(f.sum()), center=int(st.sum()), steady=int(sd.sum()), vvv=int(vv.sum()), ge05=int((vv & (N.b.abs() >= .5)).sum()))
L = N[vv]; print('split survivors:', L.tid.nunique(), 'different stars;', 'also in the published short list:', len(set(L.tid) & set(pd.read_csv('data/shortlist.csv').tid))); print(L[['tid', 'a', 'b', 'ea', 'eb', 'ax', 'ay', 'sb']].merge(S[['tid', 'm213', 'dm213', 'nfl']], on='tid').round(2).to_string()); print('first exposure only, stars tried', (~N.duplicated('tid')).sum(), 'left', int((vv & ~N.duplicated('tid')).sum()))
T = pd.DataFrame(out).T[['start', 'measured', 'forced', 'catalog', 'f062', 'center', 'steady', 'oct12', 'sept', 'noflag', 'vvv', 'ge05']]; T.to_csv('out/checks/null_stored_counts.csv'); print(T.to_string()); print(S[ri][['tid', 'm213', 'dm213', 'dm184', 'p5_F213', 'p5_F184']].round(3).to_string())
