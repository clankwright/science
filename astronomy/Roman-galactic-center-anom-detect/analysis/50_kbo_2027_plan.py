"""Where to point in 2027 to get a second night for all bright dataset K Kuiper belt candidates.

For each date, the ranging clouds (analysis/45_kbo_ranging.py; Earth observer) of the 12 Kuiper
belt candidates (K26, which moves east and is likely much closer, is listed separately) are pooled;
the script finds the single pointing that holds the largest share of every cloud inside a
circle of radius 1.0 deg (DECam), 0.75 deg (Subaru HSC) and the share inside a 0.4 deg circle
(about one Roman WFI field) around each candidate's own median position. It also lists the solar
elongation of the field.

Output: out/kbo2/plan_2027.csv.  Usage: .venv/bin/python analysis/50_kbo_2027_plan.py
"""
import importlib.util, os, numpy as np, pandas as pd
from astropy.time import Time
from astropy.coordinates import get_body, SkyCoord, solar_system_ephemeris
import astropy.units as u

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location('rng45', os.path.join(HERE, '45_kbo_ranging.py'))
R = importlib.util.module_from_spec(spec); spec.loader.exec_module(R)
DATES = ['2027-03-15', '2027-04-15', '2027-05-15', '2027-06-15', '2027-07-15', '2027-08-15', '2027-09-15', '2027-10-15', '2028-07-15']


def sep(ra1, de1, ra2, de2):
    r1, d1, r2, d2 = map(np.radians, (ra1, de1, ra2, de2))
    return np.degrees(np.arccos(np.clip(np.sin(d1) * np.sin(d2) + np.cos(d1) * np.cos(d2) * np.cos(r1 - r2), -1, 1)))


def main():
    kbos = [c for c in R.BRIGHT if c not in ('K26',)]
    jd = Time(DATES).jd
    clouds = {c: R.predict(c, jd) for c in R.BRIGHT}
    rows = []
    for j, d in enumerate(DATES):
        with solar_system_ephemeris.set('builtin'):
            sun = get_body('sun', Time(d))
        allra = np.concatenate([clouds[c][0][:, j] for c in kbos]); allde = np.concatenate([clouds[c][1][:, j] for c in kbos])
        elong = SkyCoord(np.median(allra) * u.deg, np.median(allde) * u.deg).separation(SkyCoord(sun.ra, sun.dec)).deg
        # grid search for the best single pointing (maximize the mean per-candidate fraction)
        g_ra = np.median(allra) + np.linspace(-2, 2, 41) / np.cos(np.radians(np.median(allde)))
        g_de = np.median(allde) + np.linspace(-1, 1, 21)
        for name, rad in (('DECam', 1.0), ('HSC', 0.75)):
            best = (-1, None)
            for a in g_ra:
                for b in g_de:
                    fr = np.mean([(sep(clouds[c][0][:, j], clouds[c][1][:, j], a, b) < rad).mean() for c in kbos])
                    if fr > best[0]: best = (fr, (a, b))
            a, b = best[1]
            per = {c: (sep(clouds[c][0][:, j], clouds[c][1][:, j], a, b) < rad).mean() for c in kbos}
            rows.append(dict(date=d, elong_deg=elong, instrument=name, ra=a, dec=b, mean_frac=best[0], min_frac=min(per.values()),
                             worst=min(per, key=per.get), K05=per['K05']))
        r95 = {c: R.summarize(clouds[c][0][:, [j]], clouds[c][1][:, [j]]).r95.iloc[0] for c in R.BRIGHT}
        rows.append(dict(date=d, elong_deg=elong, instrument='r95 arcmin (K05, max of KBOs, K26)', ra=r95['K05'],
                         dec=max(r95[c] for c in kbos), mean_frac=r95['K26']))
        rows.append(dict(date=d, elong_deg=elong, instrument='Roman 0.4 deg circle, own center', ra=np.nan, dec=np.nan,
                         mean_frac=np.mean([(sep(clouds[c][0][:, j], clouds[c][1][:, j], *[np.median(clouds[c][0][:, j]), np.median(clouds[c][1][:, j])]) < 0.4).mean() for c in kbos])))
    O = pd.DataFrame(rows); O.to_csv('out/kbo2/plan_2027.csv', index=False)
    with pd.option_context('display.width', 250, 'display.max_rows', 100):
        print(O.round(3).to_string(index=False))


if __name__ == '__main__':
    main()
