"""Is a dataset K Kuiper belt candidate the lost TNO 2020 KO54 (15 Subaru observations, 28-day arc in
2020; JPL 3-sigma RA uncertainty ~21 deg in Sept 2026)?

For each candidate whose sky motion is near the JPL prediction, fit one orbit to the 2020 observations
plus the candidate's two F106 track points (start and end, 4.04 h apart). Model: barycentric two-body
with the Sun's GM increased by the planets' (adequate for a ~30 AU object over 6 years at the
arcsecond level), light-time iterated, observer barycentric positions from JPL Horizons (geocenter for
the 2020 data, Roman -211 for ours). A true link fits all points at the astrometric noise level; a
false one needs a large residual. Runs locally (needs network for Horizons and the MPC)."""
import json, re, numpy as np, pandas as pd, requests
from scipy.optimize import least_squares
from scipy.integrate import solve_ivp

AU = 149597870.7; C = 299792.458 / AU * 86400                       # au/day
GM = 0.01720209895 ** 2 * (1 + 1 / 1047.35 + 1 / 3497.9 + 1 / 22902.9 + 1 / 19412.2 + 1 / 328900.56)
TT_UTC = 69.184 / 86400                                               # 2017-2026, TDB ~ TT
OUT = 'out/ko54'


def mpc_obs(desig='2020 KO54'):
    r = requests.get('https://data.minorplanetcenter.net/api/get-obs', json={'desigs': [desig], 'output_format': ['OBS80']}, timeout=60)
    rows = []
    for l in r.json()[0]['OBS80'].splitlines():
        y, mo, d = int(l[15:19]), int(l[20:22]), float(l[23:32])
        ra = (int(l[32:34]) + int(l[35:37]) / 60 + float(l[38:44]) / 3600) * 15
        s = -1 if l[44] == '-' else 1
        de = s * (int(l[45:47]) + int(l[48:50]) / 60 + float(l[51:56]) / 3600)
        jd = pd.Timestamp(year=y, month=mo, day=int(d)).to_julian_date() + (d - int(d))
        rows.append(dict(jd_utc=jd, ra=ra, dec=de, code=l[77:80], sig=0.15))
    return pd.DataFrame(rows)


def horizons_vec(target, jd_tdb):
    """Barycentric ICRF positions (au) of `target` at TDB Julian dates."""
    out = []
    for chunk in np.array_split(np.asarray(jd_tdb), max(1, len(jd_tdb) // 40)):
        q = dict(format='json', COMMAND=f"'{target}'", CENTER="'500@0'", EPHEM_TYPE='VECTORS', REF_PLANE='FRAME',
                 VEC_TABLE='1', OUT_UNITS='AU-D', TLIST_TYPE='JD', TIME_TYPE='TDB', CSV_FORMAT='YES',
                 TLIST=' '.join(f"'{t:.8f}'" for t in chunk))
        t = requests.get('https://ssd.jpl.nasa.gov/api/horizons.api', params=q, timeout=120).json()['result']
        body = t.split('$$SOE')[1].split('$$EOE')[0].strip().splitlines()
        for l in body:
            f = [x.strip() for x in l.split(',')]
            out.append([float(f[0]), float(f[2]), float(f[3]), float(f[4])])
    a = np.array(out); a = a[np.argsort(a[:, 0])]
    idx = np.searchsorted(a[:, 0], np.asarray(jd_tdb) - 1e-7)
    assert np.allclose(a[idx, 0], jd_tdb, atol=1e-6)
    return a[idx, 1:]


def horizons_state(desig, jd_tdb):
    q = dict(format='json', COMMAND=f"'DES={desig};'", CENTER="'500@0'", EPHEM_TYPE='VECTORS', REF_PLANE='FRAME',
             VEC_TABLE='2', OUT_UNITS='AU-D', TLIST_TYPE='JD', TIME_TYPE='TDB', CSV_FORMAT='YES', TLIST=f"'{jd_tdb:.6f}'")
    l = requests.get('https://ssd.jpl.nasa.gov/api/horizons.api', params=q, timeout=120).json()['result']
    f = [float(x) for x in l.split('$$SOE')[1].split('$$EOE')[0].strip().split(',')[2:8]]
    return np.array(f)


def propagate(x0, t0, ts):
    f = lambda t, y: np.r_[y[3:], -GM * y[:3] / np.linalg.norm(y[:3]) ** 3]
    ts = np.atleast_1d(ts); out = np.zeros((len(ts), 3))
    for sgn in (1, -1):
        m = (ts - t0) * sgn >= 0
        if not m.any(): continue
        tt = ts[m]; o = np.argsort((tt - t0) * sgn)
        s = solve_ivp(f, (t0, tt[o][-1]), x0, t_eval=tt[o], rtol=1e-11, atol=1e-13, method='DOP853')
        r = np.zeros((m.sum(), 3)); r[o] = s.y[:3].T; out[m] = r
    return out


def model_radec(x0, t0, t_obs, obs_xyz):
    tau = np.zeros(len(t_obs))
    for _ in range(3):
        p = propagate(x0, t0, t_obs - tau)
        rho = p - obs_xyz; tau = np.linalg.norm(rho, axis=1) / C
    ra = np.degrees(np.arctan2(rho[:, 1], rho[:, 0])) % 360
    dec = np.degrees(np.arcsin(rho[:, 2] / np.linalg.norm(rho, axis=1)))
    return ra, dec


def resid(x0, t0, D):
    ra, dec = model_radec(x0, t0, D.jd_tdb.values, D[['ox', 'oy', 'oz']].values)
    dra = ((ra - D.ra.values + 180) % 360 - 180) * np.cos(np.radians(D.dec.values)) * 3600
    ddec = (dec - D.dec.values) * 3600
    return np.r_[dra / D.sig.values, ddec / D.sig.values], dra, ddec


def fit(D, x_init, t0):
    s = least_squares(lambda x: resid(x, t0, D)[0], x_init, x_scale=np.r_[np.full(3, 1e-3), np.full(3, 1e-6)], method='lm')
    r, dra, ddec = resid(s.x, t0, D)
    return s.x, dra, ddec, (r ** 2).sum()


def run(cands=None):
    import os; os.makedirs(OUT, exist_ok=True)
    O = mpc_obs(); O['jd_tdb'] = O.jd_utc + TT_UTC
    O[['ox', 'oy', 'oz']] = horizons_vec('399', O.jd_tdb.values)
    t0 = O.jd_tdb.mean()
    x_jpl = horizons_state('2020 KO54', t0)
    x20, dra, ddec, chi = fit(O, x_jpl, t0)
    print(f'2020 only: rms {np.sqrt(np.mean(np.r_[dra, ddec] ** 2)):.3f}", chi2 {chi:.1f} for {2 * len(O)} values', flush=True)
    V = pd.read_csv('out/orion/k_kbo_skyrates.csv'); A = pd.read_csv('out/orion/k_kbo_candidates.csv').set_index('id')
    k = np.array([-0.945, -0.339]); V['dv'] = np.hypot(V.vra - k[0], V.vdec - k[1])
    cands = cands or list(V.sort_values('dv').id[:12])
    rows = []
    for cid in cands:
        v = V.set_index('id').loc[cid]; a = A.loc[cid]
        T_h = 4.04
        tR = np.array([a.t0_mjd, a.t0_mjd + T_h / 24]) + 2400000.5     # t0_mjd is UTC mid-exposure of the first frame
        ra1 = a.ra0 + v.vra * T_h / 3600 / np.cos(np.radians(a.dec0)); de1 = a.dec0 + v.vdec * T_h / 3600
        R = pd.DataFrame(dict(jd_utc=tR, ra=[a.ra0, ra1], dec=[a.dec0, de1], code='289', sig=0.25))
        R['jd_tdb'] = R.jd_utc + TT_UTC
        R[['ox', 'oy', 'oz']] = horizons_vec('-211', R.jd_tdb.values)
        D = pd.concat([O, R], ignore_index=True)
        # start from the 2020-only orbit shifted along the line of variation: scan the heliocentric distance scale
        best = None
        for scl in np.linspace(0.9, 1.1, 9):
            xi = x20.copy(); xi[:3] *= scl; xi[3:] /= np.sqrt(scl)
            try:
                x, dra, ddec, chi = fit(D, xi, t0)
            except Exception as e:
                continue
            if best is None or chi < best[3]: best = (x, dra, ddec, chi)
        x, dra, ddec, chi = best
        r = np.linalg.norm(x[:3]); v2 = np.dot(x[3:], x[3:]); a_ = 1 / (2 / r - v2 / GM)
        hvec = np.cross(x[:3], x[3:]); e = np.linalg.norm(np.cross(x[3:], hvec) / GM - x[:3] / r)
        rows.append(dict(id=cid, F106=A.F106_phot[cid], chi2=chi, n=2 * len(D), rms_2020=np.sqrt(np.mean(np.r_[dra[:-2], ddec[:-2]] ** 2)),
                         res_roman_ra=dra[-2:].round(2).tolist(), res_roman_dec=ddec[-2:].round(2).tolist(), a=a_, e=e))
        print(rows[-1], flush=True)
    R = pd.DataFrame(rows).sort_values('chi2'); R.to_csv(f'{OUT}/link_fits.csv', index=False)
    return R


if __name__ == '__main__':
    run()
