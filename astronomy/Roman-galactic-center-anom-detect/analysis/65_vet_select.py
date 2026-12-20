# Combine the batch forced photometry (analysis/62_batch_eval.py, lc/vet62_summary.csv) with VVV 30-day
# scatter (63, 64) and cut the relaxed pool to a short list. Magnitude changes are relative to the plan 3
# (Oct 7) median; positive = fainter. Cuts, each reported with the controls that fail it:
#  forced   F184 and F213 Oct 19 changes exist, |dm| >= 0.25, same sign, agree within 0.05 + 3 sigma
#  catalog  forced F213 agrees with the catalog F213 change within 0.10 (pool stars)
#  f062     where F062 is well measured (error < 0.05), it agrees with F213 within 0.15 + 3 sigma
#  center   offset-aperture asymmetry |ax|, |ay| < 0.3 in F213 (variable is the target, not a neighbor)
#  steady   Oct 7 intra-night scatter in F213 < 0.05
#  oct12    Oct 12 (F158, color-predicted) not fainter than the fainter of Oct 7 / Oct 19 by > 0.05 + 3 sigma
#  sept     Sep 15 / Sep 30 F213 not brighter than the brighter Oct date by > 0.10 + 3 sigma
#  noflag   no "do not use" pixel in the Oct 19 F213 aperture (flagged pixels fake fades: 2,428 of 2,563 such
#           pool stars fade, and the clean pool stars' catalog changes mostly fail forced photometry)
#  vvv      VVV 2010-2019 30-day-median scatter < 0.09 and largest excursion < 0.25 (where measured)
import pandas as pd, numpy as np, sys
S = pd.read_csv('out/relaxed/vet62_summary.csv')
V = pd.read_csv('out/relaxed/vet_targets_vlc.csv')[['tid', 'sd30', 'exc']]
C = pd.read_csv('out/relaxed/controls_vlc.csv')[['tid', 'sd30', 'exc']]
S = S.merge(pd.read_csv('out/relaxed/vet_p5_nfl.csv'), on='tid', how='left')
S = S.merge(pd.concat([V[~V.tid.isin(C.tid)], C]), on='tid', how='left')
def e(c): return S[c + '_e'].fillna(9)
cut = {}
a, b = S.p5_F184, S.p5_F213
cut['forced'] = a.notna() & b.notna() & (b.abs() >= 0.25) & (np.sign(a) == np.sign(b)) & ((a - b).abs() < 0.05 + 3 * np.hypot(e('p5_F184'), e('p5_F213')))
cut['catalog'] = (S.grp != 'pool') | ((S.p5_F213 - S.dm213).abs() < 0.10)
wm = S.p5_F062.notna() & (e('p5_F062') < 0.05)
cut['f062'] = ~wm | ((S.p5_F062 - b).abs() < 0.15 + 3 * np.hypot(e('p5_F062'), e('p5_F213')))
cut['center'] = ~((S.ax_F213.abs() >= 0.3) | (S.ay_F213.abs() >= 0.3))
cut['steady'] = ~(S.p3_F213_sd >= 0.05)
hi = np.maximum(0, b); lo = np.minimum(0, b)
cut['oct12'] = S.p4_F158.isna() | (S.p4_F158 < hi + 0.05 + 3 * e('p4_F158'))
sep_ok = pd.Series(True, index=S.index)
for c in ['p1_F213', 'p2_F213']: sep_ok &= S[c].isna() | (S[c] > lo - 0.10 - 3 * e(c))
cut['sept'] = sep_ok
cut['noflag'] = ~(S.nfl > 0)
cut['vvv'] = ~((S.sd30 >= 0.09) | (S.exc >= 0.25))
K = pd.DataFrame(cut); S['pass'] = K.all(axis=1)
pool = S.grp == 'pool'; ctl = ~pool
print('pool', pool.sum(), 'measured on Oct 19 (F184+F213):', (pool & a.notna() & b.notna()).sum())
run = pool.copy()
for k in K:
    run &= K[k]; print(f'{k:8s} pool left {run.sum():5d}   controls failing: {", ".join(S.grp[ctl & ~K[k]].str.replace("skydex_", "")) or "-"}')
sel = S[S['pass']].copy(); sel['dir'] = np.where(sel.p5_F213 < 0, 'brighten', 'fade')
print('\npassing pool stars:', (sel.grp == 'pool').sum(), sel[sel.grp == 'pool'].dir.value_counts().to_dict())
print('passing controls:', ', '.join(sel.grp[sel.grp != 'pool'].str.replace('skydex_', '')))
cols = ['tid', 'grp', 'ra', 'dec', 'm213', 'p5_F213', 'p5_F184', 'p5_F062', 'p4_F158', 'p1_F213', 'p2_F213', 'ax_F213', 'ay_F213', 'sd30']
sel.sort_values('p5_F213')[cols].to_csv('out/relaxed/vet_shortlist.csv', index=False)
print(sel[sel.grp == 'pool'].sort_values('p5_F213')[cols].round(3).head(40).to_string())
