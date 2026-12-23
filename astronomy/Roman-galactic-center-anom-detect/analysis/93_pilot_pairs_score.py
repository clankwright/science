"""Score the search 2 pilot (tables from 91): cuts, two-filter match, recovery of fakes, false rate from three controls,
and what happened at the known stars of this field. Usage: python 93_pilot_pairs_score.py DIR"""
import sys, warnings, numpy as np, pandas as pd; warnings.filterwarnings("ignore")
from scipy.spatial import cKDTree
O = sys.argv[1]; THR = float(sys.argv[2]) if len(sys.argv) > 2 else 6; F = ('F213', 'F184')
def cut(d): return d[(d.sn.abs() > THR) & (d.good > .85) & (d.chi2 < 3) & (d.opp < .6) & (d.move < 1.2) & (np.sign(d.flux) == np.sign(d.sn)) & (d.lowref > 2)]
def off(a, b): return np.c_[(b[0] - a[0]) * C * 3600, (b[1] - a[1]) * 3600]
D = {(f, k): pd.read_csv(f'{O}/det_{f}_{k}.csv') for f in F for k in ('real', 'fake', 'null')}; C = np.cos(np.radians(D['F213', 'real'].dec.median())); r0, d0 = D['F213', 'real'][['ra', 'dec']].median()
xy = lambda d: np.c_[(d.ra - r0) * C * 3600, (d.dec - d0) * 3600]
def match(a, b, shift=(0, 0), r=.05, fr=None):
    A, B = xy(a) + shift, xy(b); T = cKDTree(B)
    if fr is None:
        fr = np.zeros(2)
        for q in (.3, .1, .06): d, j = T.query(A + fr, distance_upper_bound=q); k = np.isfinite(d); fr = fr + np.median(B[j[k]] - (A + fr)[k], 0)
    d, j = T.query(A + fr, distance_upper_bound=r); k = np.isfinite(d); m = a[k].reset_index(drop=True).join(b.iloc[j[k]].reset_index(drop=True), rsuffix='_2'); m['sep'] = d[k]; return m, fr
R = {}
for k in ('real', 'null', 'fake'):
    a, b = cut(D['F213', k]), cut(D['F184', k]); m, fr = match(a, b); same = np.sign(m.sn) == np.sign(m.sn_2); sh = np.mean([len(match(a, b, s, fr=fr)[0]) for s in ((3, 0), (-3, 0), (0, 3), (0, -3))]) / 2
    print(f'{k}: peaks {len(D["F213", k])}/{len(D["F184", k])}, after cuts {len(a)}/{len(b)}, frame offset {fr.round(3)}; both filters same sign {same.sum()}, opposite sign {(~same).sum()}, chance same-sign (shifted) {sh:.0f}'); R[k] = m[same].reset_index(drop=True)
    for lo in (8, 10, 15): q = (m.sn.abs() > lo) & (m.sn_2.abs() > lo); print(f'   both S/N > {lo}: same {(q & same).sum()}, opposite {(q & ~same).sum()}')
fk = pd.read_csv(f'{O}/fakes.csv'); fk = fk[fk.in213 & fk.in184].reset_index(drop=True)
for run, name in (('fake', 'recovered'), ('real', 'already there')):
    ok = {}
    for f, n in (('F213', '213'), ('F184', '184')):
        d = cut(D[f, run]); t = cKDTree(d[['x', 'y']].values); s, j = t.query(fk[['x' + n, 'y' + n]].values, distance_upper_bound=.6); g = np.isfinite(s); g[g] = np.sign(d.flux.values[j[g]]) == np.sign(fk['f' + n].values[g]); ok[n] = g
    fk[name] = ok['213'] & ok['184']; fk[name + '213'] = ok['213']
fk = fk[~fk['already there213']]; s = fk[fk.kind == 'star'].copy(); s['adm'] = s.dm.abs(); s['mag'] = np.floor(s.m213); print('\nfakes on stars, recovered in both filters (rows F213 mag, columns change in mag):'); print(s.pivot_table(index='mag', columns='adm', values='recovered', aggfunc=['mean', 'size']).round(2).to_string())
q = s[(s.m213 >= 17.5) & (s.m213 < 18.5)]; print('STOP TEST, 0.3 mag at F213 17.5-18.5:', q[q.adm == .3].recovered.agg(['sum', 'size']).tolist(), 'F213 alone', int(q[q.adm == .3].recovered213.sum()))
v = fk[fk.kind == 'empty'].copy(); v['mag'] = np.floor(v.m213 * 2) / 2; print('new light at random places:'); print(v.groupby('mag').recovered.agg(['mean', 'size']).round(2).T.to_string())
R['real']['dm213'] = -2.5 * np.log10(np.clip(1 + R['real'].flux / R['real'].base, .01, None)); R['real'].to_csv(f'{O}/pairs_real.csv', index=False)
R['null'].to_csv(f'{O}/pairs_null.csv', index=False)
# final cuts: S/N > SN in both filters, star-like in both (chi2 < 1.5), fewer than 4 others within 150 px
def final(m, sn): n = np.array([len(q) - 1 for q in cKDTree(m[['x', 'y']]).query_ball_point(m[['x', 'y']], 150)]); return (np.minimum(m.sn.abs(), m.sn_2.abs()) > sn) & (np.maximum(m.chi2, m.chi2_2) < 1.5) & (n < 4)
def ffinal(sn):
    """the same S/N and shape cuts for the fakes (they are too dense for the clump cut)"""
    ok = np.ones(len(fk), bool)
    for f, n in (('F213', '213'), ('F184', '184')):
        d = cut(D[f, 'fake']); d = d[(d.sn.abs() > sn) & (d.chi2 < 1.5)]; s, j = cKDTree(d[['x', 'y']].values).query(fk[['x' + n, 'y' + n]].values, distance_upper_bound=.6); ok &= np.isfinite(s)
    return ok
print('\nfinal cuts:')
for sn in (6, 7, 8, 10):
    q = ffinal(sn); w = (fk.kind == 'star') & fk.m213.between(17.5, 18.5); print(f'  S/N > {sn}: real {final(R["real"], sn).sum()}, null {final(R["null"], sn).sum()}; fakes at F213 17.5-18.5: ' + ', '.join(f'{a} mag {q[w & (fk.dm.abs() == a)].mean():.2f}' for a in (.2, .3, .5, 1)))
S = pd.read_csv('data/shortlist.csv')[['tid', 'ra', 'dec', 'm213', 'p5_F213', 'p5_F184']]; S.loc[len(S)] = [-8, 266.81044, -27.59163, np.nan, np.nan, np.nan]; S = S[(abs(S.ra - r0) < .08) & (abs(S.dec - d0) < .08)]
for r in S.itertuples():
    o = []
    for f in F: d = D[f, 'real']; s = np.hypot((d.ra - r.ra) * C, d.dec - r.dec) * 3600; i = s.idxmin(); e = d.loc[i]; o.append(f'{f} {s[i]:.3f}" S/N {e.sn:.1f} chi2 {e.chi2:.1f} dm {-2.5 * np.log10(max(1 + e.flux / e.base, .01)):.2f}')
    print('known', r.tid, round(r.m213, 2), 'catalog dm', round(r.p5_F213, 2), round(r.p5_F184, 2), '|', *o)
q = R['real'][final(R['real'], 8)]; print(q[['ra', 'dec', 'sn', 'sn_2', 'nref', 'dm213', 'chi2', 'chi2_2', 'sep']].round(5).to_string())
