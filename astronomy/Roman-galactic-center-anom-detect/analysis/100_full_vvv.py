"""VVV 2010-2019 history of the 327 strong new gray stars -> out/full_vet/vvv_stats.csv
30-day medians (3+ good points), scatter sd30, largest excursion exc, scatter rank against field stars of the same Ks."""
import numpy as np, pandas as pd
T = pd.read_csv('data/full/new_strong_gray.csv'); V = pd.read_csv('out/full_vet/vvv.csv'); L = pd.read_parquet('out/full_vet/lc.parquet')
F = pd.read_csv('out/relaxed/virac_lc_stats.csv'); F = F[F.field & (F.nb >= 5)]
c = np.cos(np.radians(28.9)); g = L[(L.phot_flag == 0) & (L.ambiguous_match == 0)]; R = []
for n, t in T.iterrows():
    s = np.hypot((V.ra - t.ra) * c, V.de - t.dec) * 3600; r = dict(n=n, nvvv=int((s < 1.5).sum()))
    if s.min() < .2:                                    # farther matches are neighbors (their Ks is 1-2 mag too bright)
        v = V.loc[s.idxmin()]; r.update(sid=int(v.sourceid), sep=s.min(), ks=v.phot_ks_mean_mag, ndet=v.ks_n_det, namb=v.ks_n_amb)
        o = s[(s < 1.5) & (s > s.min())]; r['brighter_nb'] = bool((V.loc[o.index].phot_ks_mean_mag < v.phot_ks_mean_mag - .5).any())
        q = g[g.sourceid == v.sourceid]; b = q.groupby((q.mjdobs // 30).astype(int)).mag.agg(['median', 'size']); b = b[b['size'] >= 3]['median']
        r['nb'] = len(b)
        if len(b) >= 5:
            m = b.median(); f = F[(F.med - m).abs() < .25]
            r.update(sd30=b.std(), med=m, lo=b.min(), hi=b.max(), exc=(b - m).abs().max(), pct=100 * (f.sd30 < b.std()).mean() if len(f) > 20 else np.nan)
    R.append(r)
D = T.reset_index(names='k').merge(pd.DataFrame(R), left_on='k', right_on='n').drop(columns='k')
D['vvv'] = np.select([D.ks.isna(), D.sd30.isna(), (D.sd30 >= .09) | (D.exc >= .25)], ['none', 'thin', 'variable'], 'quiet')
D.to_csv('out/full_vet/vvv_stats.csv', index=False)
if __name__ == '__main__':
    print(pd.crosstab(D.vvv, np.where(D.dm213 < 0, 'brighter', 'fainter')))
    print('variable, but no worse than field at that Ks (pct<90):', ((D.vvv == 'variable') & (D.pct < 90)).sum())
    print(D[D.vvv == 'none'].m213_oct7.describe().round(2).to_dict())
    w = D[D.ks.notna()]; o = w.m213_oct7 - w.ks; print('Oct7 F213 - Ks', o.describe().round(2).to_dict())
    print(D[D.vvv == 'quiet'].assign(o=lambda x: x.m213_oct7 - x.ks).sort_values('dm213')[['n', 'ra', 'dec', 'm213_oct7', 'dm213', 'dm184', 'sn', 'solid', 'ks', 'o', 'sep', 'nvvv', 'sd30', 'exc', 'pct', 'brighter_nb']].round(3).to_string())
