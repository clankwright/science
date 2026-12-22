#!/usr/bin/env python3
"""Step 2: Recover known asteroids in Roman Dataset B (program 1054) L4 catalogs.

Runs on the Roman Research Nexus (kernel romannexus-2026.3).

For each execution plan:
  1. Load exposure footprints (obs_1054_plan{N}_all.csv from MAST, IM_60_5 only).
  2. SkyBoT cone search (geocentric) at three epochs; quadratic interpolation in time.
  3. Shift geocentric positions to Roman's position (JPL Horizons spacecraft -211).
  4. Find exposures whose footprint contains each predicted position.
  5. Match to the L4 catalog (nearest source); control = same sky position in
     exposures taken > 0.5 h earlier or later (a static star is present there too).
Outputs per plan: asteroid_pred_plan{N}.csv, asteroid_obs_plan{N}.csv.
"""

import os
import sys
import time
import numpy as np
import pandas as pd
import requests
import fsspec
from matplotlib.path import Path
from astropy.coordinates import SkyCoord
from astropy.time import Time
import astropy.units as u
from astroquery.imcce import Skybot
from astroquery.jplhorizons import Horizons
from astroquery.mast import MastMissions, conf

conf.timeout = 600
WORK = os.environ.get('ROMAN_GC_WORK', 'work')
SLIM = os.path.join(WORK, 'cats_slim')
os.makedirs(SLIM, exist_ok=True)
V_MAX = 22.0
CONE_DEG = 2.8
MATCH_AS = 0.3
CTRL_DT_H = 0.5
CAT_COLS = ['ra', 'dec', 'kron_abmag', 'kron_abmag_err', 'psf_flux', 'psf_flux_err',
            'sharpness', 'roundness1', 'ellipticity', 'warning_flags', 'image_flags']

m = MastMissions(mission='roman')
AU_KM = 149597870.7


def log(*a):
    print(*a, flush=True)


def load_footprints(plan):
    a = pd.read_csv(os.path.join(WORK, f'obs_1054_plan{plan}_all.csv'))
    a = a[a.ma_table_name == 'IM_60_5'].reset_index(drop=True)
    a['t'] = Time(list(a.exposure_start_time.str.replace('T', ' ').str[:23])).mjd + 30 / 86400
    polys = [np.array(s.split()[2:], float).reshape(-1, 2) for s in a.s_region]
    a['ra_c'] = [p[:, 0].mean() for p in polys]
    a['dec_c'] = [p[:, 1].mean() for p in polys]
    return a, polys


def roman_geocentric(mjds):
    """Roman position relative to Earth's center (km, ICRF equatorial) at mjds."""
    out = []
    for k in range(0, len(mjds), 50):
        e = Horizons(id='-211', location='500@399', epochs=list(mjds[k:k + 50])).vectors(refplane='earth')
        out.append(np.column_stack([np.asarray(e[c], dtype=float) for c in ('x', 'y', 'z')]) * AU_KM)
    return np.vstack(out)


def skybot_epochs(center, epochs):
    out = []
    for t in epochs:
        for k in range(3):
            try:
                r = Skybot.cone_search(center, CONE_DEG * u.deg, Time(t, format='mjd'), location='500').to_pandas()
                r['t'] = t
                out.append(r)
                break
            except Exception as e:
                log('  skybot retry', type(e).__name__, str(e)[:100])
                time.sleep(10)
    return out


def unitvec(ra, dec):
    ra, dec = np.radians(ra), np.radians(dec)
    return np.stack([np.cos(dec) * np.cos(ra), np.cos(dec) * np.sin(ra), np.sin(dec)], -1)


def predict(a, polys, plan):
    t0, t1 = a.t.min(), a.t.max()
    epochs = [t0, (t0 + t1) / 2, t1]
    allv = np.vstack(polys)
    center = SkyCoord(allv[:, 0].mean() * u.deg, allv[:, 1].mean() * u.deg)
    sbs = skybot_epochs(center, epochs)
    key = 'Name'
    common = set(sbs[0][key])
    for s in sbs[1:]:
        common &= set(s[key])
    log(f'plan {plan}: skybot objects at all 3 epochs: {len(common)}')
    base = sbs[1][sbs[1][key].isin(common) & (sbs[1].V < V_MAX)].drop_duplicates(key).set_index(key)
    log(f'plan {plan}: V<{V_MAX}: {len(base)}')
    # geocentric cartesian at 3 epochs, quadratic in time
    P = []
    for s in sbs:
        s = s.drop_duplicates(key).set_index(key).loc[base.index]
        P.append(unitvec(s.RA.values, s.DEC.values) * (s.geodist.values[:, None] * AU_KM))
    P = np.stack(P)  # (3, n, 3)
    T = np.array(epochs)
    # Roman positions at exposure times
    tt = a.t.values
    ugrid = np.unique(np.round(tt, 3))
    R = roman_geocentric(ugrid)
    Rx = np.vstack([np.interp(tt, ugrid, R[:, i]) for i in range(3)]).T
    # Lagrange quadratic weights per exposure time
    w = np.stack([((tt - T[1]) * (tt - T[2])) / ((T[0] - T[1]) * (T[0] - T[2])),
                  ((tt - T[0]) * (tt - T[2])) / ((T[1] - T[0]) * (T[1] - T[2])),
                  ((tt - T[0]) * (tt - T[1])) / ((T[2] - T[0]) * (T[2] - T[1]))], 1)  # (nexp, 3)
    rows = []
    paths = [Path(p) for p in polys]
    bbox = np.array([[p[:, 0].min(), p[:, 0].max(), p[:, 1].min(), p[:, 1].max()] for p in polys])
    for j, name in enumerate(base.index):
        geo = np.einsum('ek,kd->ed', w, P[:, j, :])  # (nexp, 3)
        v = geo - Rx
        ra = np.degrees(np.arctan2(v[:, 1], v[:, 0])) % 360
        dec = np.degrees(np.arcsin(v[:, 2] / np.linalg.norm(v, axis=1)))
        inb = np.where((ra >= bbox[:, 0]) & (ra <= bbox[:, 1]) & (dec >= bbox[:, 2]) & (dec <= bbox[:, 3]))[0]
        for i in inb:
            if paths[i].contains_point((ra[i], dec[i])):
                o = base.loc[name]
                rows.append(dict(name=name, number=o.Number, V=o.V, type=o.Type, ra=ra[i], dec=dec[i],
                                 idx=i, file=a.fileSetName.iloc[i], filt=a.optical_element.iloc[i],
                                 det=a.detector.iloc[i], t=a.t.iloc[i]))
    pred = pd.DataFrame(rows)
    pred.to_csv(os.path.join(WORK, f'asteroid_pred_plan{plan}.csv'), index=False)
    log(f'plan {plan}: predicted detections {len(pred)}, objects {pred.name.nunique() if len(pred) else 0}')
    return pred


_cache = {}


def getcat(fset):
    if fset in _cache:
        return _cache[fset]
    p = os.path.join(SLIM, fset + '.parquet')
    if not os.path.exists(p):
        fn = fset + '_cat.parquet'
        for k in range(4):
            try:
                url = m.get_cloud_uri_map(fn)[fn]
                with fsspec.open(url, 'rb', block_size=2 ** 20) as f:
                    df = pd.read_parquet(f, columns=CAT_COLS)
                df.to_parquet(p, index=False)
                break
            except Exception as e:
                log('  cat retry', fn, type(e).__name__, str(e)[:80])
                time.sleep(5)
    df = pd.read_parquet(p)
    if len(_cache) > 300:
        _cache.clear()
    _cache[fset] = df
    return df


def nearest(cat, ra, dec):
    d = np.hypot((cat.ra.values - ra) * np.cos(np.radians(dec)), cat.dec.values - dec) * 3600
    j = int(np.argmin(d))
    return d[j], cat.iloc[j]


def measure(a, polys, pred, plan):
    paths = [Path(p) for p in polys]
    out = []
    for n, r in enumerate(pred.itertuples()):
        cat = getcat(r.file)
        d, s = nearest(cat, r.ra, r.dec)
        ctrl = []
        cand = np.where(np.abs(a.t.values - r.t) * 24 > CTRL_DT_H)[0]
        for i in cand:
            if paths[i].contains_point((r.ra, r.dec)):
                d2, _ = nearest(getcat(a.fileSetName.iloc[i]), r.ra, r.dec)
                ctrl.append(float(d2))
                if len(ctrl) >= 2:
                    break
        cmin = min(ctrl) if ctrl else np.nan
        hit = (d < MATCH_AS) and (np.isnan(cmin) or cmin > d + 0.2)
        out.append(dict(name=r.name, number=r.number, V=r.V, type=r.type, filt=r.filt, det=r.det, t=r.t,
                        ra_pred=r.ra, dec_pred=r.dec, ra_obs=s.ra, dec_obs=s.dec, sep_as=d,
                        mag=s.kron_abmag, mag_err=s.kron_abmag_err, psf_flux=s.psf_flux,
                        psf_flux_err=s.psf_flux_err, sharpness=s.sharpness, roundness=s.roundness1,
                        ellipticity=s.ellipticity, flags=s.warning_flags, ctrl_min_as=cmin, hit=hit))
        if n % 100 == 0:
            log(f'  plan {plan}: {n}/{len(pred)}')
            pd.DataFrame(out).to_csv(os.path.join(WORK, f'asteroid_obs_plan{plan}.partial.csv'), index=False)
    res = pd.DataFrame(out)
    res.to_csv(os.path.join(WORK, f'asteroid_obs_plan{plan}.csv'), index=False)
    log(f'plan {plan}: detections {len(res)}, hits {int(res.hit.sum())}, '
        f'objects with hit {res[res.hit].name.nunique()} of {res.name.nunique()}')
    log(res.groupby('filt').hit.agg(['sum', 'size']).to_string())
    return res


def main(plans):
    for plan in plans:
        a, polys = load_footprints(plan)
        pred = predict(a, polys, plan)
        if len(pred):
            measure(a, polys, pred, plan)
    log('ALL DONE')


if __name__ == '__main__':
    main([int(x) for x in sys.argv[1:]] or [3, 4, 5])
