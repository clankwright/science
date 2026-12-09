# Cross-night linking by statistical ranging.
# A tracklet gives position and sky motion at one time, but not the distance (rho) or radial
# velocity (rhodot). For a grid of (rho, rhodot) we build heliocentric states, keep bound
# main-belt-like orbits, propagate them with two-body motion around the Sun, and predict the
# Roman-centric position and sky motion at a later time. A later tracklet that falls inside the
# predicted cloud with matching motion is a link candidate.
import sys
sys.path.insert(0, '/home/jovyan/work/roman_gc')
import numpy as np, pandas as pd
from astropy.time import Time
from astropy.coordinates import get_body_barycentric_posvel
import known_asteroids as ka

AU = 149597870.7          # km
GM = 0.01720209895 ** 2   # AU^3/day^2 (Gaussian constant squared)
_rom = {}


def roman_helio(mjd):
    """Roman heliocentric position (AU) and velocity (AU/day), ICRS equatorial."""
    mjd = float(np.round(mjd, 4))
    if mjd not in _rom:
        t = Time([mjd - 0.01, mjd, mjd + 0.01], format='mjd', scale='utc')
        g = ka.roman_geocentric(t.mjd) / AU                                     # (3, 3) geocentric Roman
        pe, ve = get_body_barycentric_posvel('earth', t); ps, vs = get_body_barycentric_posvel('sun', t)
        E = (pe.xyz - ps.xyz).to('AU').value.T
        r = E + g
        _rom[mjd] = (r[1], (r[2] - r[0]) / 0.02)
    return _rom[mjd]


def unit(ra, dec):
    ra, dec = np.radians(ra), np.radians(dec)
    return np.stack([np.cos(dec) * np.cos(ra), np.cos(dec) * np.sin(ra), np.sin(dec)], -1)


def kepler_propagate(r0, v0, dt):
    """Universal-variable two-body propagation, vectorized over states (N, 3); dt in days."""
    mu = GM; sq = np.sqrt(mu)
    r0n = np.linalg.norm(r0, axis=1); vr0 = np.sum(r0 * v0, 1) / r0n
    alpha = 2 / r0n - np.sum(v0 * v0, 1) / mu
    x = sq * np.abs(alpha) * dt
    def C(z):
        return np.where(z > 1e-8, (1 - np.cos(np.sqrt(np.abs(z)))) / np.where(z > 1e-8, z, 1),
               np.where(z < -1e-8, (np.cosh(np.sqrt(np.abs(z))) - 1) / np.where(z < -1e-8, -z, 1), 0.5))
    def S(z):
        sz = np.sqrt(np.abs(z))
        return np.where(z > 1e-8, (sz - np.sin(sz)) / np.where(z > 1e-8, sz ** 3, 1),
               np.where(z < -1e-8, (np.sinh(sz) - sz) / np.where(z < -1e-8, sz ** 3, 1), 1 / 6))
    for _ in range(50):
        z = alpha * x * x
        F = r0n * vr0 / sq * x * x * C(z) + (1 - alpha * r0n) * x ** 3 * S(z) + r0n * x - sq * dt
        dF = r0n * vr0 / sq * x * (1 - alpha * x * x * S(z)) + (1 - alpha * r0n) * x * x * C(z) + r0n
        step = F / dF; x = x - step
        if np.all(np.abs(step) < 1e-10): break
    z = alpha * x * x
    f = 1 - x * x / r0n * C(z); g = dt - x ** 3 / sq * S(z)
    r = f[:, None] * r0 + g[:, None] * v0; rn = np.linalg.norm(r, axis=1)
    fd = sq / (rn * r0n) * (alpha * x ** 3 * S(z) - x); gd = 1 - x * x / rn * C(z)
    v = fd[:, None] * r0 + gd[:, None] * v0
    return r, v


def ranging_states(t, ra, dec, vra, vdec, rho=np.geomspace(0.3, 5.0, 140), rhodot=np.linspace(-0.03, 0.03, 61),
                   a_rng=(1.0, 6.0), e_max=0.6):
    """Heliocentric states consistent with a tracklet at time t (MJD). vra (deg/day, already times cos dec)
    and vdec (deg/day). Returns r (N,3), v (N,3), and the (rho, rhodot) used."""
    R, VR = roman_helio(t)
    u = unit(ra, dec)
    e_ra = np.array([-np.sin(np.radians(ra)), np.cos(np.radians(ra)), 0.0])
    e_de = np.array([-np.sin(np.radians(dec)) * np.cos(np.radians(ra)), -np.sin(np.radians(dec)) * np.sin(np.radians(ra)), np.cos(np.radians(dec))])
    du = np.radians(vra) * e_ra + np.radians(vdec) * e_de                     # d(u)/dt, 1/day
    P, D = np.meshgrid(rho, rhodot, indexing='ij'); P, D = P.ravel(), D.ravel()
    r = R + P[:, None] * u; v = VR + D[:, None] * u + P[:, None] * du
    rn = np.linalg.norm(r, axis=1); a = 1 / (2 / rn - np.sum(v * v, 1) / GM)
    h = np.cross(r, v); e = np.linalg.norm(np.cross(v, h) / GM - r / rn[:, None], axis=1)
    ok = (a > a_rng[0]) & (a < a_rng[1]) & (e < e_max)
    return r[ok], v[ok], P[ok], D[ok]


def predict_sky(r0, v0, t0, t1):
    """Roman-centric RA/Dec (deg) and sky motion (deg/day, RA times cos dec) at t1 for states at t0
    (light-time ignored; it shifts all predictions alike by a small amount)."""
    r, v = kepler_propagate(r0, v0, t1 - t0)
    R, VR = roman_helio(t1)
    d = r - R; dv = v - VR; dn = np.linalg.norm(d, axis=1)
    ra = np.degrees(np.arctan2(d[:, 1], d[:, 0])) % 360; dec = np.degrees(np.arcsin(d[:, 2] / dn))
    u = d / dn[:, None]; du = (dv - np.sum(dv * u, 1)[:, None] * u) / dn[:, None]
    rr = np.radians(ra); dd = np.radians(dec)
    e_ra = np.stack([-np.sin(rr), np.cos(rr), np.zeros_like(rr)], -1)
    e_de = np.stack([-np.sin(dd) * np.cos(rr), -np.sin(dd) * np.sin(rr), np.cos(dd)], -1)
    return ra, dec, np.degrees(np.sum(du * e_ra, 1)), np.degrees(np.sum(du * e_de, 1))


def tracklet_motion(r):
    """Tracklet row -> (t, ra, dec, vra*cosd, vdec) in deg and deg/day, at the first point."""
    dt = r.t2 - r.t1; cosd = np.cos(np.radians(r.dec1))
    return r.t1, r.ra1, r.dec1, (r.ra2 - r.ra1) * cosd / dt, (r.dec2 - r.dec1) / dt


def link(T0, T1, pos_tol_as=20.0, vel_tol=0.08):
    """For each tracklet in T0, find tracklets in T1 that fall inside its ranging cloud.
    Score = min over cloud of position mismatch (arcsec) with motion mismatch within vel_tol
    (fraction of the predicted rate). Returns candidate links."""
    out = []
    for i, r in T0.iterrows():
        t, ra, dec, vra, vde = tracklet_motion(r)
        rs, vs, P, D = ranging_states(t, ra, dec, vra, vde)
        if len(rs) == 0: continue
        for t1, g in T1.groupby(T1.t1.round(2)):
            pra, pde, pvra, pvde = predict_sky(rs, vs, t, float(g.t1.mean()))
            cosd = np.cos(np.radians(pde.mean()))
            for j, q in g.iterrows():
                _, qra, qde, qvra, qvde = tracklet_motion(q)
                # move cloud to q's exact time using its predicted motion
                dtq = q.t1 - float(g.t1.mean())
                px = (pra + pvra / np.cos(np.radians(pde)) * dtq - qra) * cosd * 3600
                py = (pde + pvde * dtq - qde) * 3600
                dpos = np.hypot(px, py)
                rate = np.hypot(pvra, pvde)
                dvel = np.hypot(pvra - qvra, pvde - qvde) / rate
                m = dvel < vel_tol
                if m.any() and dpos[m].min() < pos_tol_as:
                    k = np.argmin(np.where(m, dpos, np.inf))
                    out.append(dict(i=i, j=j, dpos=dpos[k], dvel=dvel[k], rho=P[k], rhodot=D[k], ncloud=len(rs)))
    return pd.DataFrame(out)


def fit_orbit(obs, r0, v0, t0, prior=True):
    """Least-squares two-body orbit through astrometric observations.
    obs: DataFrame with t, ra, dec (deg). Starts from state (r0, v0) at t0 (AU, AU/day).
    Returns state at t0, rms residual (arcsec), per-observation residuals."""
    from scipy.optimize import least_squares
    T = obs.t.values; RA = obs.ra.values; DE = obs.dec.values; cosd = np.cos(np.radians(DE))
    Rs = np.array([roman_helio(t)[0] for t in T])
    def resid(p):
        out = []
        for k, t in enumerate(T):
            r, _ = kepler_propagate(p[None, :3], p[None, 3:], t - t0)
            d = r[0] - Rs[k]; dn = np.linalg.norm(d)
            # light-time: object position at t - dn/c
            r, _ = kepler_propagate(p[None, :3], p[None, 3:], t - t0 - dn * 0.0057755183)
            d = r[0] - Rs[k]; dn = np.linalg.norm(d)
            ra = np.degrees(np.arctan2(d[1], d[0])) % 360; de = np.degrees(np.arcsin(d[2] / dn))
            out += [((ra - RA[k] + 180) % 360 - 180) * cosd[k] * 3600, (de - DE[k]) * 3600]
        if prior:
            # main-belt prior: soft walls on a (1.7-4.5 AU) and e (< 0.35), and a weak pull of e toward 0.12
            el = orbit_elements(p)
            a = el['a'] if el['a'] > 0 else 50.0
            out += [10 * max(0, 1.7 - a), 10 * max(0, a - 4.5), 10 * max(0, el['e'] - 0.35), 0.5 * (el['e'] - 0.12)]
        return np.array(out)
    s = least_squares(resid, np.r_[r0, v0], x_scale=np.r_[[0.01] * 3, [1e-4] * 3], method='lm')
    res = resid(s.x)[:2 * len(T)].reshape(-1, 2)
    return s.x, float(np.sqrt(np.mean(np.sum(res ** 2, 1)))), res


def predict_from_state(p, t0, times):
    """Roman-centric RA/Dec (deg) at times for state p at t0, with light-time."""
    out = []
    for t in np.atleast_1d(times):
        R = roman_helio(t)[0]
        r, _ = kepler_propagate(p[None, :3], p[None, 3:], t - t0); dn = np.linalg.norm(r[0] - R)
        r, _ = kepler_propagate(p[None, :3], p[None, 3:], t - t0 - dn * 0.0057755183)
        d = r[0] - R; dn = np.linalg.norm(d)
        out.append((np.degrees(np.arctan2(d[1], d[0])) % 360, np.degrees(np.arcsin(d[2] / dn))))
    return np.array(out)


def orbit_elements(p):
    r, v = p[:3], p[3:]; rn = np.linalg.norm(r)
    a = 1 / (2 / rn - v @ v / GM); h = np.cross(r, v)
    e = np.linalg.norm(np.cross(v, h) / GM - r / rn)
    # inclination relative to the ecliptic (ICRS -> ecliptic rotation by obliquity)
    eps = np.radians(23.4392911); hz = -np.sin(eps) * h[1] + np.cos(eps) * h[2]
    return dict(a=a, e=e, i=np.degrees(np.arccos(hz / np.linalg.norm(h))))


def fit_link(r0row, r1row):
    """Two tracklets (rows with t1, ra1, dec1, t2, ra2, dec2) -> best orbit (state at r0row.t1)."""
    t, ra, dec, vra, vde = tracklet_motion(r0row)
    rs, vs, P, D = ranging_states(t, ra, dec, vra, vde, rho=np.geomspace(0.5, 5.0, 80), rhodot=np.linspace(-0.02, 0.02, 41),
                                  a_rng=(1.7, 4.5), e_max=0.35)
    if len(rs) == 0: return None
    obs = pd.DataFrame(dict(t=[r0row.t1, r0row.t2, r1row.t1, r1row.t2], ra=[r0row.ra1, r0row.ra2, r1row.ra1, r1row.ra2],
                            dec=[r0row.dec1, r0row.dec2, r1row.dec1, r1row.dec2]))
    # start from the ranging states closest to the second tracklet, try a few
    pra, pde, _, _ = predict_sky(rs, vs, t, r1row.t1)
    dpos = np.hypot((pra - r1row.ra1) * np.cos(np.radians(pde)), pde - r1row.dec1) * 3600
    best = None
    for k in np.argsort(dpos)[:5]:
        try:
            p, rms, res = fit_orbit(obs, rs[k], vs[k], t)
        except Exception:
            continue
        if best is None or rms < best[1]: best = (p, rms, res)
    return best
