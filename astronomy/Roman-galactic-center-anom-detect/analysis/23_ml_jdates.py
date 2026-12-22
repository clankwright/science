"""Add dataset J (program 1054 plan 2, Sep 29-30) photometry for microlensing candidate 3, on the same
comparison set as analysis/22_ml_vet.py (run 22 first).
Run: python analysis/23_ml_jdates.py   Output: $ROMAN_GC_WORK/lc/ml_vet_phot_J_cand3.csv
F213 is measured against plan 3 F213 directly; F087/F146 against a color prediction from plan 3."""
import numpy as np, pandas as pd
from concurrent.futures import ThreadPoolExecutor
from matplotlib.path import Path as _P
from astropy.time import Time
from rpaths import W, load
V22 = load('22_ml_vet.py'); L, TARGETS, exposures, comps, measure_one = V22.L, V22.TARGETS, V22.exposures, V22.comps, V22.measure_one


def jexposures(ra, dec, plan=2):
    a = pd.read_csv(f'{W}/obs_1054_plan{plan}_all.csv'); a = a[a.ma_table_name == 'IM_66_6_V2'].reset_index(drop=True)
    polys = [np.array(s.split()[2:], float).reshape(-1, 2) for s in a.s_region]
    k = [i for i, q in enumerate(polys) if L.full_inside(_P(q), np.array([ra]), np.array([dec]), 3.0)[0]]
    a = a.loc[k]
    a['t'] = Time(list(a.exposure_start_time.str[:23])).mjd + a.exposure_time / 2 / 86400
    return pd.DataFrame({'plan': plan, 'fs': a.fileSetName.values, 'filt': a.optical_element.values, 't': a.t.values})


def vet_j(name):
    ra, dec = TARGETS[name]
    E = pd.DataFrame(exposures(ra, dec), columns=['plan', 'j', 'fs', 'filt', 't'])
    ref = E[(E.plan == 3) & (E.filt == 'F213')].iloc[0]
    cra, cdec, m0, ra, dec = comps(ref.fs, ra, dec)
    E3 = E[E.plan == 3][['plan', 'fs', 'filt', 't']]
    J = jexposures(ra, dec)
    A_ = pd.concat([E3, J], ignore_index=True)
    RA = np.r_[ra, cra]; DE = np.r_[dec, cdec]
    with ThreadPoolExecutor(3) as ex:
        F = np.vstack(list(ex.map(measure_one, [(fs, RA, DE) for fs in A_.fs])))
    with np.errstate(all='ignore'): M = -2.5 * np.log10(F)
    base3 = {f: np.nanmedian(M[((A_.filt == f) & (A_.plan == 3)).values], 0) for f in ('F062', 'F184', 'F213')}
    out = []
    for i, g in A_[A_.plan == 2].iterrows():
        y = M[i]
        if g.filt == 'F213':
            with np.errstate(all='ignore'):
                d = y - base3['F213']; zp = np.nanmedian(d[1:]); r = d[1:] - zp
                out.append(dict(target=name, plan=2, filt=g.filt, t=g.t, fs=g.fs, method='same_filter', dm=d[0] - zp,
                                err=1.4826 * np.nanmedian(np.abs(r - np.nanmedian(r)))))
            continue
        X = np.vstack([base3[f] for f in ('F062', 'F184', 'F213')]).T; Ad = np.c_[np.ones(len(X)), X]
        ok = np.isfinite(y) & np.all(np.isfinite(X), 1); ok[0] = False
        if ok.sum() < 20: continue
        w = ok.copy()
        for _ in range(3):
            c, *_ = np.linalg.lstsq(Ad[w], y[w], rcond=None); r = y - Ad @ c
            s = 1.4826 * np.nanmedian(np.abs(r[ok] - np.nanmedian(r[ok]))); w = ok & (np.abs(r) < 4 * s)
        out.append(dict(target=name, plan=2, filt=g.filt, t=g.t, fs=g.fs, method='color_pred', dm=r[0], err=s))
    print(f'{name}: {len(J)} J exposures measured', flush=True)
    return pd.DataFrame(out)


if __name__ == '__main__': vet_j('cand3').to_csv(f'{W}/lc/ml_vet_phot_J_cand3.csv', index=False)
