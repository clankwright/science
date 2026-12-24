"""Compare Roman F213 on both dates with the VVV level and classify the 327 stars -> out/full_vet/class.csv
Normal level: F213(search scale) = Ks + 1.98 (script 69, scatter 0.1) + 0.20 (search magnitudes minus Roman catalog).
VVV blends light within about 0.5", so Roman magnitudes are first put on total light within 0.5" (from the stamps)."""
import glob, os, numpy as np, pandas as pd
D = pd.read_csv('out/full_vet/vvv_stats.csv'); PX = .11; yy, xx = np.mgrid[-20:21, -20:21]; rr = np.hypot(xx, yy) * PX
def ap(im, r): m = (rr < r) & np.isfinite(im); return np.nansum(im[m]) / m.sum() * (rr < r).sum()
Z = {}; A = []
for t in D.itertuples():
    if t.job not in Z: Z[t.job] = np.load(glob.glob(f'out/.cache/full95/{t.job}_*stamps.npz')[0] if glob.glob(f'out/.cache/full95/{t.job}_*stamps.npz') else f'out/.cache/full95/{t.job}_stamps.npz')
    z = Z[t.job]; q = np.flatnonzero(z['idx'] == t.idx); st = z['st'][q[0]][0].astype(float); o = {}
    for nm, im in (('19', st[0]), ('7', st[1])):
        im = im - np.nanpercentile(im, 10); o['core' + nm] = ap(im, .17); o['tot' + nm] = ap(im, .5)
    A.append(o)
D = pd.concat([D, pd.DataFrame(A)], axis=1)
ratio = D.tot7 / D.core7; iso = np.nanpercentile(ratio, 5); D['extra'] = 2.5 * np.log10((ratio / iso).clip(1))          # mag of extra neighbor light within 0.5"
OFF = 2.18; base = D.med.fillna(D.ks) + OFF
D['b7'] = D.m213_oct7 - base; D['b19'] = D.b7 + D.dm213                       # star alone; + = below VVV
D['t7'] = D.b7 - D.extra; D['t19'] = D.t7 - 2.5 * np.log10((D.tot19 / D.tot7).clip(.01))   # all light within 0.5"
lo, hi = D[['t7', 't19']].min(axis=1), D[['t7', 't19']].max(axis=1)
D['past'] = np.select([D.vvv.isin(['none', 'thin']), (D.vvv == 'variable') & (D.pct >= 90), D.vvv == 'variable'], ['none', 'variable', 'noisy'], 'quiet')
D['level'] = np.select([D.ks.isna(), (hi > .35) & (lo > -.35), (hi > .35), lo < -.35], ['none', 'below', 'both', 'above'], 'near')
D.to_csv('out/full_vet/class.csv', index=False)
if __name__ == '__main__':
    print('isolated ratio', round(iso, 3), 'extra', D.extra.describe().round(2).to_dict()); s = np.where(D.dm213 < 0, 'brighter', 'fainter')
    print(pd.crosstab([D.past, s], D.level)); print(D[['b7', 'b19', 't7', 't19']].describe().round(2))
    k = D[(D.level.isin(['above', 'near'])) & D.past.isin(['quiet', 'noisy'])]; print(k.sort_values('t19')[['n', 'ra', 'dec', 'm213_oct7', 'dm213', 'dm184', 's', 'ks', 'extra', 'b7', 'b19', 't7', 't19', 'sd30', 'pct', 'past', 'level', 'sep']].round(2).to_string())
