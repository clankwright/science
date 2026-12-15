"""Orbit-fit test of the ITF tracklets that are consistent with a candidate's ranging cloud
(out/kbo2/itf_matches.csv from analysis/47_kbo_itf.py).

For each (candidate, tracklet) pair: fit a two-body barycentric orbit (Sun plus planet masses,
light time iterated) to the Roman stacked positions (sigma 0.1") plus the tracklet's positions
(sigma 0.3"; geocentric observer, topocentric parallax at 40 AU is under 0.25"). Start from the
5 ranging samples closest in position. A true link fits at chi2 ~ number of values; a
chance pairing of two unrelated objects needs a large residual or an implausible orbit. A soft
prior (e < 0.5, ecliptic inclination < 40 deg) is added to the fit, because with two short arcs
years apart an unbound orbit can fit almost any pair.

Output: out/kbo2/itf_link_fits.csv.
Usage: .venv/bin/python -I analysis/51_kbo_itf_link.py [pairs]   (pairs: three-epoch test, after the first run)
"""
import gzip, importlib.util, os, numpy as np, pandas as pd
from scipy.optimize import least_squares

HERE = os.path.dirname(os.path.abspath(__file__)); os.chdir(os.path.dirname(HERE))
spec = importlib.util.spec_from_file_location('rng45', os.path.join(HERE, '45_kbo_ranging.py'))
R = importlib.util.module_from_spec(spec); spec.loader.exec_module(R)
L = R.L


def itf_rows(keys, path='out/kbo2/dl_itf/itf.txt.gz'):
    want = {k.split('|')[0]: k.split('|')[1] for k in keys}
    rows = []
    with gzip.open(path, 'rt', errors='replace') as f:
        for l in f:
            trk = l[5:12].strip()
            if trk in want and l[77:80] == want[trk] and len(l) >= 80 and l[14] not in 'sSvVrRX':
                y, mo, d = int(l[15:19]), int(l[20:22]), float(l[23:32])
                ra = (int(l[32:34]) + int(l[35:37]) / 60 + float(l[38:44]) / 3600) * 15
                de = (int(l[45:47]) + int(l[48:50]) / 60 + float(l[51:56]) / 3600) * (-1 if l[44] == '-' else 1)
                jd = pd.Timestamp(year=y, month=mo, day=int(d)).to_julian_date() + d - int(d)
                rows.append(dict(key=trk + '|' + l[77:80], jd_utc=jd, ra=ra, dec=de, sig=0.3))
    return pd.DataFrame(rows)


def resid(x, t0, D):
    tau = np.zeros(len(D))
    for _ in range(2):
        P = R.kepler(np.repeat(x[None, :3], len(D), 0), np.repeat(x[None, 3:], len(D), 0), D.jd_tdb.values - tau - t0)
        rho = P - D[['ox', 'oy', 'oz']].values; tau = np.linalg.norm(rho, axis=1) / R.C
    ra, dec = R.radec(rho)
    dra = ((ra - D.ra.values + 180) % 360 - 180) * np.cos(np.radians(D.dec.values)) * 3600
    ddec = (dec - D.dec.values) * 3600
    a, e, i = R.elements(x[None, :3], x[None, 3:])
    prior = [max(0.0, e[0] - 0.5) / 0.02, max(0.0, i[0] - 40) / 1.0]       # same orbit prior as the ranging, softened
    return np.r_[dra / D.sig.values, ddec / D.sig.values, prior]


def main():
    M = pd.read_csv('out/kbo2/itf_matches.csv')
    I = itf_rows(M.key.unique()); I['jd_tdb'] = I.jd_utc + R.TT_UTC
    I[['ox', 'oy', 'oz']] = R.earth_bary(I.jd_tdb.values)
    Rm = R.roman_obs(); Rm['sig'] = 0.1
    out = []
    for cid, g in M.groupby('id'):
        r = Rm[Rm.id == cid].copy(); r[['ox', 'oy', 'oz']] = L.horizons_vec('-211', r.jd_tdb.values)
        z = np.load(f'{R.OUT}/ranging_{cid}.npz'); t0 = float(z['t0'])
        for _, m in g.iterrows():
            tr = I[I.key == m.key]
            D = pd.concat([r[['jd_tdb', 'ra', 'dec', 'sig', 'ox', 'oy', 'oz']], tr[['jd_tdb', 'ra', 'dec', 'sig', 'ox', 'oy', 'oz']]], ignore_index=True)
            t = np.array([tr.jd_tdb.mean()]); ob = R.earth_bary(t)
            ra, de = R.apparent(z['X0'], z['V0'], t0, t, ob)
            sep = np.hypot(((ra[:, 0] - tr.ra.mean() + 180) % 360 - 180) * np.cos(np.radians(de[:, 0])), de[:, 0] - tr.dec.mean())
            best = None
            for s in np.argsort(sep)[:5]:
                x0 = np.r_[z['X0'][s], z['V0'][s]]
                try:
                    f = least_squares(resid, x0, args=(t0, D), x_scale=np.r_[np.full(3, 1e-3), np.full(3, 1e-6)], method='lm', max_nfev=3000)
                except Exception:
                    continue
                c2 = (f.fun ** 2).sum()
                if best is None or c2 < best[1]: best = (f.x, c2, f.fun)
            x, c2, fun = best
            a, e, i = R.elements(x[None, :3], x[None, 3:])
            n = len(D); rr = fun[:2 * n] * np.r_[D.sig.values, D.sig.values]
            out.append(dict(id=cid, key=m.key, code=m.code, date=pd.Timestamp(m.jd - 2440587.5, unit='D').date(), mag=m.mag, band=m.band, nval=2 * n, chi2=c2,
                            max_res_roman=np.abs(np.r_[rr[:len(r)], rr[n:n + len(r)]]).max(), max_res_trk=np.abs(np.r_[rr[len(r):n], rr[n + len(r):]]).max(),
                            a=a[0], e=e[0], i=i[0], dist=np.linalg.norm(x[:3])))
            print(out[-1], flush=True)
    O = pd.DataFrame(out).sort_values('chi2'); O.to_csv('out/kbo2/itf_link_fits.csv', index=False)
    with pd.option_context('display.width', 250, 'display.max_rows', 200):
        print(O.round(3).to_string(index=False))



def pairs():
    """Three-epoch test: Roman plus two fit-ok tracklets from different nights (>= 10 days apart).
    Two short arcs years apart can almost always be joined by some eccentric orbit; a third
    epoch removes that freedom. Output: out/kbo2/itf_link_pairs.csv."""
    F = pd.read_csv('out/kbo2/itf_link_fits.csv')
    F = F[(F.chi2 < 2 * F.nval) & (F.max_res_trk < 0.6)]
    I = itf_rows(F.key.unique()); I['jd_tdb'] = I.jd_utc + R.TT_UTC
    I[['ox', 'oy', 'oz']] = R.earth_bary(I.jd_tdb.values)
    Rm = R.roman_obs(); Rm['sig'] = 0.1
    out = []
    for cid, g in F.groupby('id'):
        r = Rm[Rm.id == cid].copy(); r[['ox', 'oy', 'oz']] = L.horizons_vec('-211', r.jd_tdb.values)
        z = np.load(f'{R.OUT}/ranging_{cid}.npz'); t0 = float(z['t0'])
        keys = list(g.key); tm = {k: I[I.key == k].jd_tdb.mean() for k in keys}
        for a_ in range(len(keys)):
            for b_ in range(a_ + 1, len(keys)):
                k1, k2 = keys[a_], keys[b_]
                if abs(tm[k1] - tm[k2]) < 10: continue
                tr = I[I.key.isin([k1, k2])]
                D = pd.concat([r[['jd_tdb', 'ra', 'dec', 'sig', 'ox', 'oy', 'oz']], tr[['jd_tdb', 'ra', 'dec', 'sig', 'ox', 'oy', 'oz']]], ignore_index=True)
                best = None
                for k in (k1, k2):                                    # start from both single-link fits' nearest samples
                    t = np.array([tm[k]]); ra, de = R.apparent(z['X0'], z['V0'], t0, t, R.earth_bary(t))
                    tk = I[I.key == k]
                    sep = np.hypot(((ra[:, 0] - tk.ra.mean() + 180) % 360 - 180) * np.cos(np.radians(de[:, 0])), de[:, 0] - tk.dec.mean())
                    for s in np.argsort(sep)[:1]:
                        try:
                            f = least_squares(resid, np.r_[z['X0'][s], z['V0'][s]], args=(t0, D), x_scale=np.r_[np.full(3, 1e-3), np.full(3, 1e-6)], method='trf', max_nfev=300)
                        except Exception:
                            continue
                        c2 = (f.fun ** 2).sum()
                        if best is None or c2 < best[1]: best = (f.x, c2, f.fun)
                x, c2, fun = best; aa, e, i = R.elements(x[None, :3], x[None, 3:]); n = len(D)
                out.append(dict(id=cid, trk1=k1, trk2=k2, nval=2 * n, chi2=c2, max_res=np.abs(fun[:2 * n] * np.r_[D.sig.values, D.sig.values]).max(), a=aa[0], e=e[0], i=i[0]))
                print(out[-1], flush=True)
    O = pd.DataFrame(out).sort_values('chi2'); O.to_csv('out/kbo2/itf_link_pairs.csv', index=False)
    with pd.option_context('display.width', 250, 'display.max_rows', 200):
        print(O.round(3).to_string(index=False))


if __name__ == '__main__':
    import sys
    pairs() if 'pairs' in sys.argv else main()
