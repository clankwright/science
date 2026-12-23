"""Score the search 1 pilot: recovery of injected point-lens events by star magnitude and event time. Usage: 94_pilot_f146_score.py DIR"""
import sys, numpy as np, pandas as pd
from scipy.spatial import cKDTree
O = sys.argv[1]; f = pd.read_csv(f'{O}/fakes146.csv'); t = pd.read_csv(f'{O}/fit_fake.csv'); raw = pd.read_csv(f'{O}/lc_fake.csv', usecols=['x', 'y', 'sign']); raw = raw[raw.sign == 1]
u = np.sqrt(f.u0 ** 2); f['A'] = np.minimum((u ** 2 + 2) / u / np.sqrt(u ** 2 + 4), np.sqrt(1 + 4 / f.rho ** 2))
s, j = cKDTree(raw[['x', 'y']]).query(f[['x', 'y']], distance_upper_bound=1.5); f['peak'] = np.isfinite(s); q = t[t.ok]; s, j = cKDTree(q[['x', 'y']]).query(f[['x', 'y']], distance_upper_bound=1.5); f['ok'] = np.isfinite(s)
f['mag'] = pd.cut(f.m146, [15.9, 18, 19, 20, 21, 22, 23.6]); f['te'] = pd.cut(f.tE, [.29, .6, 1.2, 2.5, 5, 10.1]); print('fakes', len(f), 'peak', round(f.peak.mean(), 3), 'pass', round(f.ok.mean(), 3))
for c in ('peak', 'ok'): print(c, '(rows F146 mag, columns tE in h)'); print(f.pivot_table(index='mag', columns='te', values=c, observed=True).round(2).to_string())
g = f[f.A > 1.5]; print('peak magnification > 1.5, pass:'); print(g.pivot_table(index='mag', columns='te', values='ok', observed=True, aggfunc=['mean', 'size']).round(2).to_string())
b = f[(f.m146 < 20) & (f.A > 2)]; print('bright (<20), A > 2: no peak', round(1 - b.peak.mean(), 2))
q = t[t.ok & (t.S > 15)]; s, j = cKDTree(q[['x', 'y']]).query(f[['x', 'y']], distance_upper_bound=1.5); f['ok15'] = np.isfinite(s); g = f[(f.A > 1.5)]; print('final cuts with S/N > 15, A > 1.5:'); print(g.pivot_table(index='mag', columns='te', values='ok15', observed=True).round(2).to_string())
r = pd.read_csv(f'{O}/fit_real.csv'); print('pass, real frames:', {k: [int((r.ok & (r.kind == k) & (r.S > a)).sum()) for a in (7, 10, 15)] for k in ('real', 'flipped', 'shuffled')}, 'at S/N > 7, 10, 15')
z = r[r.ok & (r.kind == 'flipped') & (r.S > 15)]; print('dips: F146 mag', (27.279 - 2.5 * np.log10(z.base.clip(1))).describe().round(1).to_dict(), '| depth/flux', (z.amp / z.base).quantile([.1, .5, .9]).round(2).tolist())
