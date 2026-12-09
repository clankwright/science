# Identify tracklets against ALL known small bodies (no magnitude cut), using SkyBoT geocentric
# positions at three epochs, converted to Roman-centric positions with Horizons (Roman = -211),
# then nearest object within a generous radius. Also groups tracklets into objects.
import sys, os, time
sys.path.insert(0, '/home/jovyan/work/roman_gc')
import numpy as np, pandas as pd
import known_asteroids as ka

W = '/home/jovyan/work/roman_gc'


def skybot_all(plan, a):
    """SkyBoT cone at the start, middle and end of the plan; cached to disk."""
    p = f'{W}/skybot_all_plan{plan}.pkl'
    if os.path.exists(p):
        return pd.read_pickle(p)
    from astropy.coordinates import SkyCoord
    import astropy.units as u
    t0, t1 = a.t.min(), a.t.max(); epochs = [t0, (t0 + t1) / 2, t1]
    polys = [np.array(s.split()[2:], float).reshape(-1, 2) for s in a.s_region]
    allv = np.vstack(polys)
    center = SkyCoord(allv[:, 0].mean() * u.deg, allv[:, 1].mean() * u.deg)
    sbs = ka.skybot_epochs(center, epochs)
    pd.to_pickle((epochs, sbs), p)
    return epochs, sbs


def roman_positions(epochs, sbs, times):
    """Roman-centric RA/Dec of every object present at all three epochs, at the given MJD times.
    Returns names, V, type, ra (n_obj, n_t), dec (n_obj, n_t)."""
    key = 'Name'
    common = set(sbs[0][key])
    for s in sbs[1:]: common &= set(s[key])
    base = sbs[1][sbs[1][key].isin(common)].drop_duplicates(key).set_index(key)
    P = np.stack([ka.unitvec(*(lambda s: (s.RA.values, s.DEC.values))(s.drop_duplicates(key).set_index(key).loc[base.index]))
                  * (s.drop_duplicates(key).set_index(key).loc[base.index].geodist.values[:, None] * ka.AU_KM) for s in sbs])
    T = np.array(epochs); tt = np.asarray(times)
    ug = np.unique(np.round(tt, 3)); R = ka.roman_geocentric(ug)
    Rx = np.vstack([np.interp(tt, ug, R[:, i]) for i in range(3)]).T
    w = np.stack([((tt - T[1]) * (tt - T[2])) / ((T[0] - T[1]) * (T[0] - T[2])),
                  ((tt - T[0]) * (tt - T[2])) / ((T[1] - T[0]) * (T[1] - T[2])),
                  ((tt - T[0]) * (tt - T[1])) / ((T[2] - T[0]) * (T[2] - T[1]))], 1)
    geo = np.einsum('ek,knd->ned', w, P)            # (n_obj, n_t, 3)
    v = geo - Rx[None]
    ra = np.degrees(np.arctan2(v[..., 1], v[..., 0])) % 360
    dec = np.degrees(np.arcsin(v[..., 2] / np.linalg.norm(v, axis=-1)))
    return base.index.values, base.V.values, base.Type.values, ra, dec


def identify(P, plan, radius_as=60.0):
    """Nearest known object to each tracklet's first position at its time; also the object's
    predicted motion over the tracklet, to compare with the measured motion."""
    a, _ = ka.load_footprints(plan)
    epochs, sbs = skybot_all(plan, a)
    names, V, typ, ra, dec = roman_positions(epochs, sbs, np.r_[P.t1.values, P.t2.values])
    n = len(P); ra1, dec1, ra2, dec2 = ra[:, :n], dec[:, :n], ra[:, n:], dec[:, n:]
    out = []
    for k, r in enumerate(P.itertuples()):
        cosd = np.cos(np.radians(r.dec1))
        d = np.hypot((ra1[:, k] - r.ra1) * cosd, dec1[:, k] - r.dec1) * 3600
        j = int(np.argmin(d))
        # predicted vs measured displacement between the two exposures
        pdx = (ra2[j, k] - ra1[j, k]) * cosd * 3600; pdy = (dec2[j, k] - dec1[j, k]) * 3600
        mdx = (r.ra2 - r.ra1) * cosd * 3600; mdy = (r.dec2 - r.dec1) * 3600
        out.append(dict(id_name=names[j] if d[j] < radius_as else '', id_sep=d[j], id_V=V[j], id_type=typ[j],
                        id_motion_resid=np.hypot(pdx - mdx, pdy - mdy), nearest_name=names[j]))
    return P.join(pd.DataFrame(out, index=P.index))


def group(P, tol_as=3.0):
    """Group tracklets into objects: two tracklets are the same object if extrapolating one's linear
    motion to the other's time lands within tol_as (works within one visit, a few hours)."""
    P = P.sort_values('t1').copy(); idx = list(P.index); gid = {i: i for i in idx}
    def root(i):
        while gid[i] != i: gid[i] = gid[gid[i]]; i = gid[i]
        return i
    rows = P[['ra1', 'dec1', 'ra2', 'dec2', 't1', 't2']].to_dict('index')
    for ii, i in enumerate(idx):
        a = rows[i]; cosd = np.cos(np.radians(a['dec1']))
        vra = (a['ra2'] - a['ra1']) / (a['t2'] - a['t1']); vde = (a['dec2'] - a['dec1']) / (a['t2'] - a['t1'])
        for j in idx[ii + 1:]:
            b = rows[j]
            if b['t1'] - a['t1'] > 0.3: break
            dt = b['t1'] - a['t1']
            d = np.hypot((a['ra1'] + vra * dt - b['ra1']) * cosd, a['dec1'] + vde * dt - b['dec1']) * 3600
            if d < tol_as + 0.02 * abs(dt) * 1440:
                gid[root(j)] = root(i)
    P['obj'] = [root(i) for i in P.index]
    return P


def verify(P, cone_arcmin=30.0):
    """Targeted check for each tracklet: SkyBoT geocentric cone centered on the tracklet at its exact
    time (the 3-13' Earth-Roman parallax is inside the cone), converted to Roman-centric positions.
    Returns nearest known object, separation, and motion residual."""
    from astroquery.imcce import Skybot
    from astropy.coordinates import SkyCoord
    import astropy.units as u
    from astropy.time import Time
    out = []
    for ix, r in P.iterrows():
        res = dict(v_name='', v_sep=np.nan, v_V=np.nan, v_type='', v_motion_resid=np.nan, v_n=0)
        for k in range(3):
            try:
                t1 = Skybot.cone_search(SkyCoord(r.ra1 * u.deg, r.dec1 * u.deg), cone_arcmin * u.arcmin, Time(r.t1, format='mjd'), location='500').to_pandas()
                t2 = Skybot.cone_search(SkyCoord(r.ra1 * u.deg, r.dec1 * u.deg), cone_arcmin * u.arcmin, Time(r.t2, format='mjd'), location='500').to_pandas()
                break
            except Exception as e:
                if 'No solar system object' in str(e): t1 = t2 = pd.DataFrame(); break
                time.sleep(10)
        if len(t1):
            R = ka.roman_geocentric(np.array([r.t1, r.t2]))
            def rc(tab, Rv):
                v = ka.unitvec(tab.RA.values, tab.DEC.values) * (tab.geodist.values[:, None] * ka.AU_KM) - Rv
                return np.degrees(np.arctan2(v[:, 1], v[:, 0])) % 360, np.degrees(np.arcsin(v[:, 2] / np.linalg.norm(v, axis=1)))
            ra1, de1 = rc(t1, R[0]); cosd = np.cos(np.radians(r.dec1))
            d = np.hypot((ra1 - r.ra1) * cosd, de1 - r.dec1) * 3600; j = int(np.argmin(d))
            res.update(v_name=t1.Name.iloc[j], v_sep=d[j], v_V=t1.V.iloc[j], v_type=t1.Type.iloc[j], v_n=len(t1))
            m = t2[t2.Name == t1.Name.iloc[j]]
            if len(m):
                ra2, de2 = rc(m, R[1])
                pdx, pdy = (ra2[0] - ra1[j]) * cosd * 3600, (de2[0] - de1[j]) * 3600
                res['v_motion_resid'] = np.hypot(pdx - (r.ra2 - r.ra1) * cosd * 3600, pdy - (r.dec2 - r.dec1) * 3600)
        out.append(pd.Series(res, name=ix))
    return P.join(pd.DataFrame(out))
