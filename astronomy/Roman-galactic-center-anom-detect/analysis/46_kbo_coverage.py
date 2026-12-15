"""Which archival images could hold the dataset K Kuiper belt candidates?

Reads exposure lists pulled from public archives (out/kbo2/archive_meta/: Roman via MAST, NOIRLab
Astro Data Archive (DECam and other NOIRLab imagers), ESO raw archive, CADC (CFHT, Subaru),
MAST CAOM (HST, JWST)) and, for each night and instrument, computes the fraction of each
candidate's ranging cloud (analysis/45_kbo_ranging.py, 600 of the 3000 samples) that falls inside
a circle approximating the field of view around any of that night's pointings. Within a night a
candidate moves under 10", so one time per night is enough for this screen.

Output: out/kbo2/coverage_nights.csv (one row per candidate, instrument and night with coverage
fraction > 0.01), sorted by coverage.
Usage (archive tables are untrusted downloads): .venv/bin/python -I analysis/46_kbo_coverage.py
"""
import importlib.util, os, sys, numpy as np, pandas as pd
from astropy.time import Time

HERE = os.path.dirname(os.path.abspath(__file__)); os.chdir(os.path.dirname(HERE))
spec = importlib.util.spec_from_file_location('rng45', os.path.join(HERE, '45_kbo_ranging.py'))
R = importlib.util.module_from_spec(spec); spec.loader.exec_module(R)
META = 'out/kbo2/archive_meta'
FOV = {'decam': 1.05, 'mosaic3': 0.3, 'mosaic_2': 0.3, 'mosaic': 0.3, '90prime': 0.55, 'bok23m-90prime': 0.55, 'newfirm': 0.23,
       'OMEGACAM': 0.5, 'VIRCAM': 0.6, 'WFI': 0.25, 'FORS2': 0.06, 'FORS1': 0.06, 'HAWKI': 0.06, 'VIMOS': 0.1, 'GROND': 0.08,
       'EFOSC': 0.035, 'SOFI': 0.035, 'MegaPrime': 0.5, 'HSC': 0.75, 'SuprimeCam': 0.3, 'Suprime-Cam': 0.3, 'WFI_roman': 0.4}
OPTICAL_NIR_IMAGERS = set(FOV)


def load():
    T = []
    D = pd.read_csv(f'{META}/decam_instcal.csv')
    T.append(pd.DataFrame(dict(inst='decam', prog=D.proposal, t=pd.to_datetime(D.dateobs_center, utc=True, format='ISO8601'), ra=D.ra_center,
                               dec=D.dec_center, exp=D.exposure, filt=D.ifilter.astype(str).str[:2].str.strip(), depth=D.depth, release=D.release_date.str[:10])))
    if os.path.exists(f'{META}/decam_raw.csv'):                         # raw exposures with no instcal product
        D2 = pd.read_csv(f'{META}/decam_raw.csv'); D2 = D2[~D2.dateobs_center.str[:19].isin(set(D.dateobs_center.str[:19]))]
        T.append(pd.DataFrame(dict(inst='decam', prog=D2.proposal, t=pd.to_datetime(D2.dateobs_center, utc=True, format='ISO8601'), ra=D2.ra_center,
                                   dec=D2.dec_center, exp=D2.exposure, filt=D2.ifilter.astype(str).str[:2].str.strip(), depth=np.nan, release=D2.release_date.str[:10])))
    if os.path.exists(f'{META}/noao_other.csv'):
        D = pd.read_csv(f'{META}/noao_other.csv'); D = D[D.instrument.isin(OPTICAL_NIR_IMAGERS) & (D.proc_type.isin(['raw', 'instcal']))]
        T.append(pd.DataFrame(dict(inst=D.instrument, prog=D.proposal, t=pd.to_datetime(D.dateobs_center, utc=True, format='ISO8601'), ra=D.ra_center,
                                   dec=D.dec_center, exp=D.exposure, filt=D.ifilter.astype(str).str[:4], depth=D.depth, release=D.release_date.str[:10])))
    if os.path.exists(f'{META}/eso_raw.csv'):
        D = pd.read_csv(f'{META}/eso_raw.csv'); D = D[D.instrument.isin(OPTICAL_NIR_IMAGERS) & D.mjd_obs.notna()]
        T.append(pd.DataFrame(dict(inst=D.instrument, prog=D.prog_id, t=pd.to_datetime(Time(D.mjd_obs.values, format='mjd').isot, utc=True), ra=D.ra,
                                   dec=D.dec, exp=D.exposure, filt=D.filter_path.astype(str), depth=np.nan, release=D.release_date.astype(str).str[:10])))
    if os.path.exists(f'{META}/cadc.csv'):
        D = pd.read_csv(f'{META}/cadc.csv')
        c = D.position_bounds_samples.astype(str).str.findall(r'-?\d+\.?\d*').apply(lambda v: np.array(v, float).reshape(-1, 2))
        T.append(pd.DataFrame(dict(inst=D.instrument_name, prog=D.proposal_id, t=pd.to_datetime(Time(D.time_bounds_lower.values, format='mjd').isot, utc=True),
                                   ra=c.apply(lambda a: a[:, 0].mean()), dec=c.apply(lambda a: a[:, 1].mean()), exp=D.time_exposure,
                                   filt=D.energy_bandpassName.astype(str), depth=np.nan, release=D.dataRelease.astype(str).str[:10])))
    if os.path.exists(f'{META}/mast_hst_jwst.csv'):
        D = pd.read_csv(f'{META}/mast_hst_jwst.csv'); D = D[D.t_min.notna()]
        T.append(pd.DataFrame(dict(inst=D.obs_collection + '/' + D.instrument_name, prog=D.proposal_id.astype(str), t=pd.to_datetime(Time(D.t_min.values, format='mjd').isot, utc=True),
                                   ra=D.s_ra, dec=D.s_dec, exp=D.t_exptime, filt=D.filters.astype(str), depth=np.nan, release=D.t_obs_release.astype(str))))
        FOV.update({i: 0.04 for i in T[-1].inst.unique()})
    if os.path.exists(f'{META}/roman_wfi01_L2.csv'):
        D = pd.read_csv(f'{META}/roman_wfi01_L2.csv')
        T.append(pd.DataFrame(dict(inst='WFI_roman', prog=D.program.astype(str), t=pd.to_datetime(D.exposure_start_time, utc=True, format='ISO8601'),
                                   ra=D.ra, dec=D.dec, exp=D.exposure_time, filt=D.optical_element, depth=np.nan, release='2026')))
    A = pd.concat(T, ignore_index=True)
    A = A[A.ra.notna() & A.dec.notna() & A.t.notna()]
    A['night'] = (A.t - pd.Timedelta(hours=12)).dt.strftime('%Y-%m-%d')      # local-ish night label
    return A


def main():
    A = load(); print(A.groupby('inst').size().sort_values(ascending=False).head(30).to_string(), flush=True)
    A['key'] = A.inst + '|' + A.night
    K = A.groupby('key').t.median()
    print(len(A), 'exposures', len(K), 'instrument-nights', flush=True)
    jd = Time(K.dt.tz_localize(None).values).jd + R.TT_UTC
    obs = R.earth_bary(jd)
    groups = {k: g for k, g in A.groupby('key')}
    out = []
    for cid in R.BRIGHT:
        z = np.load(f'{R.OUT}/ranging_{cid}.npz'); sel = np.arange(0, len(z['X0']), 5)
        RA, DE = R.apparent(z['X0'][sel], z['V0'][sel], float(z['t0']), jd, obs)
        for j, key in enumerate(K.index):
            e = groups[key]; ra, dec = RA[:, j], DE[:, j]
            if np.abs(np.median(dec) - e.dec.values).min() > 15: continue
            cosd = (np.sin(np.radians(dec))[:, None] * np.sin(np.radians(e.dec.values))[None] +
                    np.cos(np.radians(dec))[:, None] * np.cos(np.radians(e.dec.values))[None] * np.cos(np.radians(ra[:, None] - e.ra.values[None])))
            inside = np.degrees(np.arccos(np.clip(cosd, -1, 1))) < FOV.get(e.inst.iloc[0], 0.05)
            frac = inside.any(1).mean()
            if frac <= 0.01: continue
            nps = inside.sum(1); ein = inside.any(0)
            out.append(dict(id=cid, inst=e.inst.iloc[0], night=e.night.iloc[0], t=K.iloc[j], progs=','.join(sorted(set(map(str, e.prog[ein])))),
                            frac=frac, nexp_med_if_covered=np.median(nps[nps > 0]), texp_in=e.exp[ein].sum(),
                            filt=','.join(sorted(set(map(str, e.filt[ein]))))[:40], depth=np.nanmedian(e.depth[ein]) if e.depth[ein].notna().any() else np.nan,
                            release=str(e.release[ein].max()), pred_ra=np.median(ra), pred_dec=np.median(dec),
                            r95_arcmin=np.percentile(np.hypot((ra - np.median(ra)) * np.cos(np.radians(dec)), dec - np.median(dec)), 95) * 60))
        print(cid, 'instrument-nights with coverage > 1%:', sum(o['id'] == cid for o in out), flush=True)
    O = pd.DataFrame(out).sort_values(['id', 'frac'], ascending=[True, False])
    O.to_csv('out/kbo2/coverage_nights.csv', index=False)
    with pd.option_context('display.width', 250, 'display.max_rows', 400, 'display.max_colwidth', 40):
        print(O.groupby('id').head(8).round(3).to_string(index=False))


if __name__ == '__main__':
    main()
