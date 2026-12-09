# False-match test: shift each predicted asteroid position by 3" and apply the same
# matching rules. Any "hit" at a shifted position is a chance coincidence with a star.
import sys, importlib
sys.path.insert(0, '/home/jovyan/work/roman_gc')
import numpy as np, pandas as pd
import known_asteroids as ka
from matplotlib.path import Path
res = []
for plan in (3, 4, 5):
    a, polys = ka.load_footprints(plan); paths = [Path(p) for p in polys]
    pred = pd.read_csv(f'/home/jovyan/work/roman_gc/asteroid_pred_plan{plan}.csv')
    pred = pred.sample(min(600, len(pred)), random_state=1)
    for dx, dy in [(3, 0), (-3, 0), (0, 3), (0, -3)]:
        for r in pred.itertuples():
            ra = r.ra + dx / 3600 / np.cos(np.radians(r.dec)); dec = r.dec + dy / 3600
            d, src = ka.nearest(ka.getcat(r.file), ra, dec)
            ctrl = []
            for i in np.where(np.abs(a.t.values - r.t) * 24 > ka.CTRL_DT_H)[0]:
                if paths[i].contains_point((ra, dec)):
                    d2, _ = ka.nearest(ka.getcat(a.fileSetName.iloc[i]), ra, dec); ctrl.append(float(d2))
                    if len(ctrl) >= 2: break
            cmin = min(ctrl) if ctrl else np.nan
            res.append(dict(plan=plan, filt=r.filt, near=d < ka.MATCH_AS,
                            hit=(d < ka.MATCH_AS) and (np.isnan(cmin) or cmin > d + 0.2), noctrl=np.isnan(cmin),
                            d=d, cmin=cmin, mag=src.kron_abmag, sharp=src.sharpness, round1=src.roundness1,
                            ell=src.ellipticity, flags=src.warning_flags, snr=src.psf_flux / src.psf_flux_err))
    print('plan', plan, 'done', flush=True)
R = pd.DataFrame(res)
R.to_csv('/home/jovyan/work/roman_gc/false_match_test.csv', index=False)
print('n', len(R), ' star within 0.3":', round(R.near.mean(), 3), ' false hit rate:', round(R.hit.mean(), 4),
      ' no control exposure:', round(R.noctrl.mean(), 3))
print(R.groupby('filt')[['near', 'hit']].mean().round(4).to_string())
for r_as in (0.3, 0.2, 0.15):
    h = (R.d < r_as) & (R.cmin.isna() | (R.cmin > R.d + 0.2))
    print(f'radius {r_as}: false hit rate {h.mean():.4f}  F062 {h[R.filt=="F062"].mean():.4f}')
# compare shapes of false hits with true asteroid hits
T = pd.concat([pd.read_csv(f'/home/jovyan/work/roman_gc/asteroid_obs_plan{p}.csv') for p in (3,4,5)])
T = T[T.hit]; T['snr'] = T.psf_flux / T.psf_flux_err
F = R[R.hit]
cols = ['mag', 'sharp', 'round1', 'ell', 'snr']
T = T.rename(columns={'sharpness':'sharp','roundness':'round1','ellipticity':'ell'})
for name, X in (('true hits', T), ('false hits', F)):
    print(name, len(X)); print(X[cols].describe(percentiles=[.1,.5,.9]).round(3).to_string())
print('false-hit flags', F.flags.value_counts().head(6).to_string()); print('true-hit flags', T.flags.value_counts().head(6).to_string())
