"""Brightness of each star on Oct 12 (and Sept, star 202) relative to Oct 7, from 104 -> data/full/top24_dates.csv
Oct 7/19 (F184, F213) and Sept (F213): same filter, zero point = median change of stars within 1.5 mag.
Oct 12 (F129, F158): magnitude the star would have at its Oct 7 brightness, predicted from its Oct 7 F184 and F213 by a local linear fit to the
80 stars nearest in color and magnitude; error = their robust scatter. S = dm158 - 0.355 (dm129 - dm158) removes unusual reddening (script 73).
rise = share of the Oct 7 -> Oct 19 flux gain already present on Oct 12 (0 = still at the Oct 7 level, 1 = at the Oct 19 level)."""
import glob, os, sys, numpy as np, pandas as pd
sg = lambda x: 1.4826 * np.nanmedian(np.abs(x - np.nanmedian(x))); R = []; T = pd.read_csv('out/top24/targets.csv').set_index('n')
for n in T.index:
    p = f'out/top24/phot/{n}.csv'
    if not os.path.exists(p): continue
    d = pd.read_csv(p); d = d[(d.bad < .1) & (d.f > np.where(d.sid == 0, 1.5, 3) * d.ef)]; d['m'] = 25 - 2.5 * np.log10(d.f); r = dict(n=n, nstar=d.sid.nunique())
    d['m'] -= d.groupby('fs').m.transform('size') * 0                    # (zero points are handled per comparison below)
    A = d.groupby(['sid', 'plan', 'filt']).m.median().unstack([1, 2]); g = lambda pl, f: A[pl, f] if (pl, f) in A else pd.Series(np.nan, A.index)
    b2, b1 = g(3, 'F213'), g(3, 'F184')
    if 0 not in A.index or not np.isfinite(b2[0]): r['note'] = 'not measured on Oct 7'; R.append(r); continue
    r.update(m213=b2[0], m184=b1[0])
    def same(x, b): k = (np.abs(b - b[0]) < 1.5) & x.notna(); k[0] = False; z = (x - b)[k]; return (x[0] - b[0] - np.nanmedian(z), sg(z)) if k.sum() > 10 else (np.nan, np.nan)
    for nm, pl, f, b in (('oct19_213', 5, 'F213', b2), ('oct19_184', 5, 'F184', b1), ('sep30_213', 2, 'F213', b2), ('sep15_213', 1, 'F213', b2)): r[nm], r[nm + '_e'] = same(g(pl, f), b)
    q = d[(d.sid == 0) & (d.plan == 3)]; r['oct7_spread'] = max([np.ptp(x.m) for _, x in q.groupby('filt') if len(x) > 1], default=np.nan)
    c = b1 - b2; P = pd.DataFrame(dict(c=c, b=b2)); w = {}
    for f in ('F129', 'F158'): w[f] = g(4, f)
    def pred(y, s):
        """residuals (measured - predicted) of star s and of its 80 neighbors in color and magnitude"""
        ok = y.notna() & P.c.notna() & P.b.notna() & (np.abs(P.b - P.b[s]) < 1.5); ok[s] = False; ok[0] = False; D = np.hypot((P.c - P.c[s]) / .1, (P.b - P.b[s]) / 1.)[ok]; k = D.nsmallest(80).index
        if len(k) < 30: return np.nan, None
        X = np.c_[np.ones(len(k)), P.c[k] - P.c[s], P.b[k] - P.b[s]]; Y = (y - P.b)[k].values; u = np.ones(len(k), bool)
        for _ in range(4): co = np.linalg.lstsq(X[u], Y[u], rcond=None)[0]; e = Y - X @ co; u = np.abs(e) < 3 * sg(e)
        return y[s] - P.b[s] - co[0], pd.Series(e, k)
    a, ea = pred(w['F158'], 0) if np.isfinite(w['F158'].get(0, np.nan)) else (np.nan, None); b, eb = pred(w['F129'], 0) if np.isfinite(w['F129'].get(0, np.nan)) else (np.nan, None)
    r.update(d158=a, e158=sg(ea) if ea is not None else np.nan, d129=b, e129=sg(eb) if eb is not None else np.nan)
    if ea is not None and eb is not None: S = (ea - .355 * (eb - ea)).dropna(); r.update(S=a - .355 * (b - a), eS=sg(S), color_dist=float(np.sort(np.abs(P.c.drop(0) - P.c[0]))[40]))
    x = r.get('S', np.nan); x = x if np.isfinite(x) else a; F = lambda m: 10 ** (-.4 * m) - 1; up = F(np.nanmean([r['oct19_213'], r['oct19_184']])); er = r.get('eS', r['e158']) if np.isfinite(r.get('S', np.nan)) else r['e158']
    r.update(oct12=x, oct12_e=er, rise=F(x) / up, rise_e=.921 * er * 10 ** (-.4 * x) / abs(up)); R.append(r)
R = pd.DataFrame(R); c = ['n', 'm213', 'm184', 'oct7_spread', 'oct19_213', 'oct19_213_e', 'oct19_184', 'd158', 'e158', 'd129', 'e129', 'oct12', 'oct12_e', 'rise', 'rise_e', 'sep30_213', 'sep30_213_e', 'sep15_213', 'sep15_213_e', 'color_dist']
R = R.reindex(columns=c); R.round(3).to_csv('data/full/top24_dates.csv', index=False); pd.set_option('display.width', 250); print(R.round(2).to_string())
# verdicts (cuts chosen after seeing the table, see top24_dates.md)
v = pd.read_csv('data/full/vetted.csv').set_index('n'); d = R.round(3); b = -np.maximum(d.oct19_213, d.oct19_184); slow = d.rise + 2 * d.rise_e < .6
d['verdict'] = np.select([d.n > 1000, d.n == 202, d.oct12.isna(), slow & (b > .9) & (d.oct12_e < .3) & (d.oct7_spread.fillna(0) < .35), slow], ['control', 'ruled out: repeats', 'no Oct 12 image', 'strong', 'possible'], 'unclear')
d.insert(1, 'ra', d.n.map(v.ra)); d.insert(2, 'dec', d.n.map(v.dec)); d.to_csv('data/full/top24_dates.csv', index=False); print(d.verdict.value_counts().to_dict())
