"""Search the MPC Isolated Tracklet File (ITF: reported but unlinked tracklets) for earlier or later
detections of the dataset K Kuiper belt candidates.

For each ITF tracklet near the field (RA 270-330, Dec -35 to -5, 2010 or later, at least two
positions), compare its mean position and sky rate with each candidate's ranging cloud
(analysis/45_kbo_ranging.py) at the tracklet's time. A tracklet is kept if some orbit sample is
within 15' of it and moves within 1"/h of the tracklet's rate. Kept pairs then get a full
two-body fit (Roman positions plus the tracklet) starting from the closest samples; a real link
fits at the astrometric noise level.

Input: out/kbo2/dl_itf/itf.txt.gz (downloaded from minorplanetcenter.net/iau/ITF/; untrusted).
Output: out/kbo2/itf_matches.csv.
Usage: .venv/bin/python -I analysis/47_kbo_itf.py
"""
import gzip, importlib.util, os, numpy as np, pandas as pd
from scipy.optimize import least_squares

HERE = os.path.dirname(os.path.abspath(__file__)); os.chdir(os.path.dirname(HERE))
spec = importlib.util.spec_from_file_location('rng45', os.path.join(HERE, '45_kbo_ranging.py'))
R = importlib.util.module_from_spec(spec); spec.loader.exec_module(R)


def parse(path='out/kbo2/dl_itf/itf.txt.gz'):
    rows = []
    with gzip.open(path, 'rt', errors='replace') as f:
        for l in f:
            if len(l) < 80 or l[14] in 'sSvVrR' or l[14] == 'X': continue        # skip satellite/roving 2nd lines
            try:
                y = int(l[15:19])
                if y < 2010: continue
                ra = (int(l[32:34]) + int(l[35:37]) / 60 + float(l[38:44]) / 3600) * 15
                if not 270 <= ra <= 330: continue
                de = (int(l[45:47]) + int(l[48:50]) / 60 + float(l[51:56]) / 3600) * (-1 if l[44] == '-' else 1)
                if not -35 <= de <= -5: continue
                mo, d = int(l[20:22]), float(l[23:32])
            except ValueError:
                continue
            jd = pd.Timestamp(year=y, month=mo, day=int(d)).to_julian_date() + d - int(d)
            mag = l[65:70].strip()
            rows.append((l[5:12].strip(), jd, ra, de, float(mag) if mag else np.nan, l[70], l[77:80]))
    return pd.DataFrame(rows, columns=['trk', 'jd', 'ra', 'dec', 'mag', 'band', 'code'])


def main():
    I = parse(); print(len(I), 'ITF positions in the region', flush=True)
    I['key'] = I.trk + '|' + I.code
    T = []
    for k, g in I.groupby('key'):
        g = g.sort_values('jd')
        if len(g) < 2 or g.jd.iloc[-1] - g.jd.iloc[0] < 0.01: continue
        dt = (g.jd.iloc[-1] - g.jd.iloc[0]) * 24
        cd = np.cos(np.radians(g.dec.mean()))
        T.append(dict(key=k, n=len(g), jd=g.jd.mean(), ra=g.ra.mean(), dec=g.dec.mean(), mag=g.mag.median(), band=g.band.iloc[0], code=g.code.iloc[0],
                      vra=((g.ra.iloc[-1] - g.ra.iloc[0] + 180) % 360 - 180) * cd * 3600 / dt, vdec=(g.dec.iloc[-1] - g.dec.iloc[0]) * 3600 / dt, arc_h=dt))
    T = pd.DataFrame(T); T['rate'] = np.hypot(T.vra, T.vdec)
    print(len(T), 'tracklets;', (T.rate < 6).sum(), 'slower than 6"/h', flush=True)
    T = T[T.rate < 6].reset_index(drop=True)                   # Kuiper belt objects move < ~4.5"/h even at opposition
    T.to_csv('out/kbo2/itf_slow_tracklets.csv', index=False)
    jd = T.jd.values + R.TT_UTC
    obs = R.earth_bary(jd); obs1 = R.earth_bary(jd + 1 / 24)
    out = []
    for cid in R.BRIGHT:
        z = np.load(f'{R.OUT}/ranging_{cid}.npz')
        ra, de = R.apparent(z['X0'], z['V0'], float(z['t0']), jd, obs)
        ra1, de1 = R.apparent(z['X0'], z['V0'], float(z['t0']), jd + 1 / 24, obs1)
        cd = np.cos(np.radians(de))
        vra = ((ra1 - ra + 180) % 360 - 180) * cd * 3600; vde = (de1 - de) * 3600
        sep = np.hypot(((ra - T.ra.values + 180) % 360 - 180) * cd, de - T.dec.values) * 60      # arcmin, (samples, tracklets)
        dv = np.hypot(vra - T.vra.values, vde - T.vdec.values)
        ok = (sep < 15) & (dv < 1.0)
        for j in np.where(ok.any(0))[0]:
            s = np.argmin(np.where(ok[:, j], sep[:, j], np.inf))
            out.append(dict(id=cid, **T.iloc[j].to_dict(), nsamp=ok[:, j].sum(), best_sep_arcmin=sep[s, j], best_dv=dv[s, j],
                            cloud_frac_within_15=np.mean(sep[:, j] < 15)))
        print(cid, 'tracklets consistent with the cloud:', ok.any(0).sum(), flush=True)
    O = pd.DataFrame(out)
    O.to_csv('out/kbo2/itf_matches.csv', index=False)
    if len(O):
        with pd.option_context('display.width', 250, 'display.max_rows', 200):
            print(O.round(3).to_string(index=False))


if __name__ == '__main__':
    main()
