# Line-of-sight star-count model: turn a cloud's front-star share (transmission floor) into a
# position along the line of sight (pc; negative = in front of the Galactic center plane).
# Runs locally (numpy only). Input: out/cmz/cloud_depth_data.json from 42_cloud_depth_data.py.
#
# Components (stars counted above the F213 cut):
#  - nuclear stellar disk (NSD): rho ~ exp(-R/Rd) exp(-|z|/H), M = 1.05e9 Msun, Rd = 88.6 pc, H = 28.4 pc
#    (Sormani et al. 2022, MNRAS 512, 1857, posterior medians; "roughly exponential"). Rd and H drawn
#    from their posteriors (Rd 88.6 +9.2/-6.9, H 28.4 +/- 5.5).
#  - nuclear star cluster (NSC): Sormani et al. 2022 eqs. 3-4 (gamma 0.71, q 0.73, a0 5.9 pc, M 6.1e7).
#  - bar/bulge: column treated as flat across |l| < 1 deg, with line-of-sight profile exp(-|s|/L),
#    L drawn 0.4-1.0 kpc. Normalized so NSD / (NSD + bar) surface density = 0.75 (0.65-0.85) at
#    l = 0.1, b = -0.1 ("70-80% in the central fields", Sormani et al. 2022 sec. 5, using the
#    Portail et al. 2017 bar).
#  - foreground disk: in front of everything; share f_fg measured from blue clear-sky stars (data).
#  - magnitude cut: count above cut ~ 10^(alpha (m_cut - mu(s) - A(s))), alpha = 0.30 +/- 0.05
#    (K-band giant luminosity function slope); far-side stars lose extra diffuse CMZ extinction
#    dA in [0, 0.4] mag across the NSD (biases the clear-sky sample toward near-side stars).
#  Same luminosity function per unit mass for NSD, NSC and bar (old populations).
import json, sys
import numpy as np

R0 = 8178.  # pc, GRAVITY 2019
rng = np.random.default_rng(1)
s = np.linspace(-3000, 3000, 6001)  # pc along the line of sight, + = far
ds = s[1] - s[0]
BSGRA = -0.046  # Sgr A* latitude: measure z from the plane through Sgr A*


def nsd(l, b, Rd, H):
    x = R0 * np.radians(l); z = R0 * np.radians(b - BSGRA)
    R = np.hypot(x, s)
    return 1.05e9 / (4 * np.pi * Rd ** 2 * H) * np.exp(-R / Rd - abs(z) / H)


def nsc(l, b):
    x = R0 * np.radians(l); z = R0 * np.radians(b - BSGRA); g, q, a0, M = 0.71, 0.73, 5.9, 6.1e7
    a = np.sqrt(x ** 2 + s ** 2 + (z / q) ** 2)
    return (3 - g) * M / (4 * np.pi * q) * a0 / (a ** g * (a + a0) ** (4 - g))


def draw():
    return dict(Rd=88.6 + abs(rng.normal()) * (9.2 if rng.random() < .5 else -6.9),
                H=max(15., rng.normal(28.4, 5.5)), L=rng.uniform(400, 1000), fn=rng.uniform(.65, .85),
                alpha=rng.normal(.30, .05), dA=rng.uniform(0, .4))


def profiles(l, b, p):
    """Return (count density of GC-distance stars along s, normalized to 1; share of bar)."""
    w_mu = 10 ** (-p['alpha'] * 5 * np.log10((R0 + s) / R0))
    n_d = nsd(l, b, p['Rd'], p['H']) + nsc(l, b)
    cdf = np.cumsum(n_d) / n_d.sum()
    w_ext = 10 ** (-p['alpha'] * p['dA'] * cdf)  # diffuse CMZ dust follows the NSD
    # bar column from the calibration point
    Sn_cal = (nsd(0.1, -0.1, p['Rd'], p['H']) + nsc(0.1, -0.1)).sum() * ds
    Sbar = Sn_cal * (1 - p['fn']) / p['fn']
    n_b = np.exp(-abs(s) / p['L']); n_b *= Sbar / (n_b.sum() * ds)
    tot = (n_d + n_b) * w_mu * w_ext
    return tot / tot.sum(), (n_b * w_mu * w_ext).sum() / tot.sum()


def T_of_s(l, b, p, ffg):
    n, fbar = profiles(l, b, p)
    return ffg + (1 - ffg) * np.cumsum(n), fbar


def invert(Tfront, l, b, ffg, ndraw=400, Tsig=0.0):
    """ffg = (lo, hi): uniform prior on the foreground-disk share. Returns s draws, T(0) draws, T(-150 pc) draws."""
    out, Tc, Te = [], [], []
    for i in range(ndraw):
        p = draw(); f = rng.uniform(*ffg)
        T = Tfront + rng.normal(0, Tsig)
        curve, fbar = T_of_s(l, b, p, f)
        Tc.append(np.interp(0, s, curve)); Te.append(np.interp(-150, s, curve))
        out.append(-3000. if T <= curve[0] else (3000. if T >= curve[-1] else np.interp(T, curve, s)))
    return np.array(out), np.array(Tc), np.array(Te)


# Floors from 41_cloud_floor.py (NOTES.md 2026-12-13), darkest 5% of cells within 3', F213 < 17.5.
# Error: Poisson (~170 cells x ~1.5 expected half-sample stars per cell, so n ~ 80 at T 0.3) plus
# 0.05 for configuration spread (not yet measured; 42_cloud_depth_data.py measures it).
FLOORS = {'Sgr C': (-0.57, -0.09, .25), '20 km/s': (-0.12, -0.08, .20), '50 km/s': (-0.02, -0.07, .42),
          'Brick': (0.253, 0.016, .30), 'dust ridge c/d': (0.40, 0.05, .43), 'dust ridge e/f': (0.49, 0.015, .31),
          'Sgr B1': (0.50, -0.05, .29), 'Sgr B2': (0.667, -0.036, .30)}
# 3-D CMZ V (Lipman et al. 2026, arXiv 2603.23327) Table 1 line-of-sight positions, pc (negative = near)
LIT = {'Sgr C': (-13.6, 17.5), '20 km/s': (-42.5, 18.7), '50 km/s': (-31.3, 14.0), 'Brick': (-75.4, 26.2),
       'dust ridge c/d': (-65, 25), 'dust ridge e/f': (-91.7, 29.8), 'Sgr B2': (-23.4, 14.8)}

if __name__ == '__main__':
    src = sys.argv[1] if len(sys.argv) > 1 else None
    if src:  # measured: Tfront (leakage removed), Tfront_err, ffg range from colors
        D = json.load(open(src))
        rows = {n: (r['l'], r['b'], r['Tfront'], r['Tfront_err'], (r['ffg_lo'], r['ffg_hi'])) for n, r in D['clouds'].items()}
    else:
        rows = {n: (l, b, T, float(np.hypot(0.035 * (T / .3) ** .5, .05)), (0., .15))
                for n, (l, b, T) in FLOORS.items()}
    res = {}
    for ffgset in ([rows[n][4] for n in rows][0], (0., 0.), (0.15, 0.15)):
        print(f'\nforeground-disk share prior {ffgset}')
        for n, (l, b, T, Ts, _) in rows.items():
            x, Tc, Te = invert(T, l, b, ffgset, Tsig=Ts)
            lo, med, hi = np.percentile(x, [16, 50, 84])
            p = dict(Rd=88.6, H=28.4, L=700, fn=.75, alpha=.3, dA=.2); fbar = profiles(l, b, p)[1]
            lit = LIT.get(n)
            print(f"{n:15s} T {T:.2f}+-{Ts:.2f} bar share {fbar:.2f} | T(center) {np.median(Tc):.2f} "
                  f"T(-150pc) {np.median(Te):.2f} | s {med:+5.0f} (-{med - lo:.0f}/+{hi - med:.0f}) pc  P(far) {(x > 0).mean():.3f}"
                  + (f" | 3-D CMZ V {lit[0]:+.0f}+-{lit[1]:.0f}" if lit else ''))
            res.setdefault(str(ffgset), {})[n] = dict(T=T, Terr=Ts, s16=lo, s50=med, s84=hi, P_far=float((x > 0).mean()),
                                                      T_center=float(np.median(Tc)), T_m150=float(np.median(Te)))
    os = __import__('os'); os.makedirs('out/cmz', exist_ok=True)
    json.dump(res, open('out/cmz/cloud_depth_model.json', 'w'), indent=1)
