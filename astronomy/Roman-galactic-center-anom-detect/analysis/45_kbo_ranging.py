"""Statistical ranging for the dataset K Kuiper belt candidates: where are they on other dates?

The Roman arc is 11 h (three stacked positions, F146 / F106 / F158), so only the position and the
sky rate are measured. Ranging: for each assumed distance from Roman (Delta) and range rate
(Delta-dot) at the middle time, fit position and angular rate to the three positions (linear motion
inside the arc is exact to 1e-4"), add 0.1" astrometric noise per position, keep orbits that are
bound with e < 0.4 and q > 20 AU (Kuiper-belt-like; K26, which moves east, gets 1.5-20 AU and
e < 0.6), and propagate with two-body Kepler motion (Sun plus planet masses; adequate at the
arcminute level over years). Observer for other epochs: the geocenter (ground-based archives;
Roman/L2 parallax at 40 AU is under 10").

Output: out/kbo2/ranging_<id>.npz (barycentric states at t_ref, a, e, i, Delta) and
out/kbo2/predict_grid.csv (median position and cloud extent per candidate per month, 2013-2028).
Usage: .venv/bin/python analysis/45_kbo_ranging.py
"""
import importlib.util, os, numpy as np, pandas as pd
from scipy.optimize import least_squares
from astropy.time import Time
from astropy.coordinates import get_body_barycentric_posvel, solar_system_ephemeris

spec = importlib.util.spec_from_file_location('ko54', os.path.join(os.path.dirname(__file__), '28_ko54_link.py'))
L = importlib.util.module_from_spec(spec); spec.loader.exec_module(L)
GM, C, TT_UTC = L.GM, L.C, L.TT_UTC
OUT = 'out/kbo2'
BRIGHT = ['K05', 'K40', 'K04', 'K03', 'K01', 'K39', 'K02', 'K31', 'K26', 'K30', 'K33', 'K32', 'K28', 'K08']
rng = np.random.default_rng(45)


def roman_obs():
    """Three stacked positions per candidate from the unidentified-object report; K28 (not in the
    report) from its F106 track ends (out/orion/k_kbo_skyrates.csv, 4.04 h apart)."""
    rows = []
    for l in open('mpc/roman_1083_unidentified.psv'):
        f = [x.strip() for x in l.split('|')]
        if len(f) > 12 and f[2].startswith('RK'):
            rows.append(dict(id='K' + f[2][2:], jd_utc=Time(f[10].rstrip('Z'), scale='utc').jd, ra=float(f[11]), dec=float(f[12])))
    D = pd.DataFrame(rows)
    V = pd.read_csv('out/orion/k_kbo_skyrates.csv').set_index('id'); A = pd.read_csv('out/orion/k_kbo_candidates.csv').set_index('id')
    for cid in ['K28']:
        v, a = V.loc[cid], A.loc[cid]
        for dt in (0, 4.04):
            rows.append(dict(id=cid, jd_utc=a.t0_mjd + 2400000.5 + dt / 24,
                             ra=a.ra0 + v.vra * dt / 3600 / np.cos(np.radians(a.dec0)), dec=a.dec0 + v.vdec * dt / 3600))
    D = pd.DataFrame(rows)
    D['jd_tdb'] = D.jd_utc + TT_UTC
    return D


def unit(ra, dec):
    ra, dec = np.radians(ra), np.radians(dec)
    return np.stack([np.cos(dec) * np.cos(ra), np.cos(dec) * np.sin(ra), np.sin(dec)], -1)


def basis(ra, dec):
    r, d = np.radians(ra), np.radians(dec)
    e_ra = np.array([-np.sin(r), np.cos(r), 0.0]); e_de = np.array([-np.sin(d) * np.cos(r), -np.sin(d) * np.sin(r), np.cos(d)])
    return e_ra, e_de


def radec(v):
    v = np.asarray(v); n = np.linalg.norm(v, axis=-1)
    return np.degrees(np.arctan2(v[..., 1], v[..., 0])) % 360, np.degrees(np.arcsin(v[..., 2] / n))


def stumpff(z):
    """Stumpff functions C(z), S(z) for elliptic (z > 0), parabolic and hyperbolic (z < 0) orbits."""
    z = np.asarray(z, float); c = np.empty_like(z); s = np.empty_like(z)
    p, n, m = z > 1e-6, z < -1e-6, np.abs(z) <= 1e-6
    q = np.sqrt(z[p]); c[p] = (1 - np.cos(q)) / z[p]; s[p] = (q - np.sin(q)) / q ** 3
    q = np.sqrt(-z[n]); c[n] = (np.cosh(q) - 1) / -z[n]; s[n] = (np.sinh(q) - q) / q ** 3
    c[m] = 0.5 - z[m] / 24; s[m] = 1 / 6 - z[m] / 120
    return c, s


def kepler(r0, v0, dt):
    """Vectorized universal-variable two-body propagation. r0, v0: (N,3); dt: (N,) days."""
    mu = GM; sq = np.sqrt(mu)
    rn = np.linalg.norm(r0, axis=1); vr = np.einsum('ij,ij->i', r0, v0) / rn
    alpha = 2 / rn - np.einsum('ij,ij->i', v0, v0) / mu
    x = sq * np.abs(alpha) * dt
    for _ in range(60):
        z = alpha * x ** 2; c, s = stumpff(z)
        F = rn * vr / sq * x ** 2 * c + (1 - alpha * rn) * x ** 3 * s + rn * x - sq * dt
        dF = rn * vr / sq * x * (1 - z * s) + (1 - alpha * rn) * x ** 2 * c + rn
        step = F / dF; x = x - step
        if np.all(np.abs(step) < 1e-12): break
    z = alpha * x ** 2; c, s = stumpff(z)
    f = 1 - x ** 2 / rn * c; g = dt - x ** 3 / sq * s
    return f[:, None] * r0 + g[:, None] * v0


def apparent(X0, V0, t0, t, obs):
    """Apparent RA/Dec from observer positions obs (M,3) at TDB times t (M,) for N states -> (N,M)."""
    N, M = len(X0), len(t)
    tau = np.zeros((N, M))
    for _ in range(2):
        dt = (t[None, :] - tau - t0).ravel()
        P = kepler(np.repeat(X0, M, 0), np.repeat(V0, M, 0), dt).reshape(N, M, 3)
        rho = P - obs[None]; tau = np.linalg.norm(rho, axis=2) / C
    return radec(rho)


def elements(X, V):
    r = np.linalg.norm(X, axis=1); v2 = np.einsum('ij,ij->i', V, V)
    a = 1 / (2 / r - v2 / GM); h = np.cross(X, V)
    e = np.linalg.norm(np.cross(V, h) / GM - X / r[:, None], axis=1)
    eps = np.radians(23.43928); hz = h[:, 2] * np.cos(eps) - h[:, 1] * np.sin(eps)     # ecliptic inclination
    i = np.degrees(np.arccos(np.clip(hz / np.linalg.norm(h, axis=1), -1, 1)))
    return a, e, i


def earth_bary(jd_tdb):
    t = Time(np.atleast_1d(jd_tdb), format='jd', scale='tdb')
    with solar_system_ephemeris.set('builtin'):
        p, _ = get_body_barycentric_posvel('earth', t)
    return p.xyz.to('au').value.T


def range_one(cid, D, n=4000):
    d = D[D.id == cid].sort_values('jd_tdb')
    t = d.jd_tdb.values; O = L.horizons_vec('-211', t)
    tr = t.mean(); Oh = L.horizons_vec('-211', np.array([tr - 0.05, tr, tr + 0.05]))
    Oref, Ovel = Oh[1], (Oh[2] - Oh[0]) / 0.1
    kbo = cid != 'K26'
    dmin, dmax, emax = (20, 90, 0.4) if kbo else (1.5, 20, 0.6)
    ra0, de0 = d.ra.mean(), d.dec.mean(); e_ra, e_de = basis(ra0, de0); cd = np.cos(np.radians(de0))
    out = []
    while sum(len(o[0]) for o in out) < n:
        M = 20 * n
        Dl = rng.uniform(dmin, dmax, M)[:, None]
        Dd = rng.uniform(-0.004, 0.004, M)[:, None]                  # object's own barycentric radial velocity, au/day (+-7 km/s)
        ra_o = d.ra.values[None] + rng.normal(0, 0.1, (M, len(d))) / 3600 / cd
        de_o = d.dec.values[None] + rng.normal(0, 0.1, (M, len(d))) / 3600

        def state(p):                                                # p: (M,4) = dRA*cos, dDec ("), rates ("/day)
            u = unit(ra0 + p[:, 0] / 3600 / cd, de0 + p[:, 1] / 3600)
            X = Oref[None] + Dl * u
            V = Ovel[None] + (Dd - (u @ Ovel)[:, None]) * u + Dl * np.radians(p[:, 2:] / 3600) @ np.array([e_ra, e_de])
            return X, V

        def res(p):
            X, V = state(p)
            tau = np.linalg.norm(X - Oref[None], axis=1) / C
            P = X[:, None] + V[:, None] * (t[None] - tau[:, None] - tr)[..., None]
            r, dd = radec(P - O[None])
            return np.concatenate([((r - ra_o + 180) % 360 - 180) * cd * 3600, (dd - de_o) * 3600], 1)
        p = np.zeros((M, 4))
        for _ in range(4):                                           # vectorized Gauss-Newton
            r0 = res(p); J = np.empty((M, r0.shape[1], 4))
            for k, h in enumerate([0.01, 0.01, 0.1, 0.1]):
                q = p.copy(); q[:, k] += h; J[:, :, k] = (res(q) - r0) / h
            p = p - np.linalg.solve(np.einsum('mik,mil->mkl', J, J), np.einsum('mik,mi->mk', J, r0)[..., None])[..., 0]
        X0s, V0s = state(p); Ds = Dl[:, 0]
        a, e, i = elements(X0s, V0s)
        q = a * (1 - e)
        ok = (a > 0) & (e < emax) & (i < 40) & ((q > 20) if kbo else (q > 1.3)) & (np.abs(res(p)).max(1) < 1.0)
        out.append((X0s[ok], V0s[ok], Ds[ok], a[ok], e[ok], i[ok]))
        print(cid, 'accepted', ok.sum(), 'of', len(ok), flush=True)
    X0, V0, Ds, a, e, i = [np.concatenate(z)[:n] for z in zip(*out)]
    np.savez(f'{OUT}/ranging_{cid}.npz', X0=X0, V0=V0, Delta=Ds, a=a, e=e, i=i, t0=tr, kbo=kbo)
    return X0, V0, tr


def predict(cid, jd_utc, observer='earth'):
    """Sample cloud (N, M) RA/Dec for one candidate at UTC JDs from the saved ranging file."""
    z = np.load(f'{OUT}/ranging_{cid}.npz')
    t = np.atleast_1d(jd_utc) + TT_UTC
    obs = earth_bary(t) if observer == 'earth' else L.horizons_vec(observer, t)
    return apparent(z['X0'], z['V0'], float(z['t0']), t, obs)


def summarize(ra, dec):
    """Median position and extent (arcmin) of each column's cloud: along RA (cos dec) and Dec, 5-95%."""
    ram = np.degrees(np.angle(np.mean(np.exp(1j * np.radians(ra)), 0))) % 360
    dra = ((ra - ram + 180) % 360 - 180) * np.cos(np.radians(dec)) * 60
    dm = np.median(dec, 0)
    p = lambda x, q: np.percentile(x, q, axis=0)
    return pd.DataFrame(dict(ra=ram + np.median(dra, 0) / 60 / np.cos(np.radians(dm)), dec=dm,
                             ra_lo=p(dra, 5), ra_hi=p(dra, 95), dec_lo=(p(dec, 5) - dm) * 60, dec_hi=(p(dec, 95) - dm) * 60,
                             r95=p(np.hypot(dra - np.median(dra, 0), (dec - dm) * 60), 95)))


if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    D = roman_obs()
    for cid in BRIGHT:
        if not os.path.exists(f'{OUT}/ranging_{cid}.npz'):
            range_one(cid, D, n=3000)
    # self-check: the clouds must reproduce the Roman positions from Roman's own position
    d = D[D.id == 'K05'].sort_values('jd_tdb'); ra, dec = predict('K05', d.jd_utc.values, observer='-211')
    print('K05 self-check, max offset from the Roman positions ("):',
          np.abs(((ra - d.ra.values + 180) % 360 - 180) * np.cos(np.radians(d.dec.values)) * 3600).max().round(2),
          np.abs((dec - d.dec.values) * 3600).max().round(2))
    months = pd.date_range('2013-01-01', '2028-12-01', freq='MS')
    jd = Time(months.to_pydatetime()).jd
    rows = []
    for cid in BRIGHT:
        ra, dec = predict(cid, jd)
        S = summarize(ra, dec); S.insert(0, 'date', months.date); S.insert(0, 'id', cid); rows.append(S)
        z = np.load(f'{OUT}/ranging_{cid}.npz')
        print(cid, f"a {np.percentile(z['a'], [5, 50, 95]).round(1)} e {np.percentile(z['e'], [5, 50, 95]).round(2)} "
                   f"i {np.percentile(z['i'], [5, 50, 95]).round(1)} Delta {np.percentile(z['Delta'], [5, 50, 95]).round(1)}")
    P = pd.concat(rows); P.to_csv(f'{OUT}/predict_grid.csv', index=False)
    with pd.option_context('display.width', 200, 'display.max_rows', 50):
        print(P[P.id == 'K05'].iloc[::6].round(3).to_string(index=False))
