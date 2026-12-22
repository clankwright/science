"""Roman catalog magnitudes on each date for the strongest new relaxed-pool stars, and the F213 - VVV Ks offset per field.
Why: `m213` in relaxed_pool_02.csv / vet_targets.csv / vet_shortlist*.csv is the PLAN 5 (Oct 19) magnitude (m5 of
54_aper_lightcurves.py), not Oct 7. Comparing it with VVV as if it were Oct 7 reverses the answer for any large change.
Needs MAST's public S3 bucket and ESO TAP. Outputs: out/relaxed/new_absphot.csv (per exposure), new_ks_offset.csv.
Usage: .venv/bin/python analysis/69_new11_absphot.py
"""
import numpy as np, pandas as pd, pyarrow.parquet as pq, pyarrow.fs as pf, pyvo
from concurrent.futures import ThreadPoolExecutor
from scipy.spatial import cKDTree
FS = pf.S3FileSystem(anonymous=True, region='us-east-1', request_timeout=20, connect_timeout=10); ZP = 31.4
L = pd.read_csv('out/relaxed/vet_shortlist_pool.csv'); L = L[L.known.isna() & (L.p5_F213.abs() >= 0.5)].set_index('tid')
E = pd.read_parquet('out/relaxed/vet62_exposures.parquet'); E = E[E.tid.isin(L.index) & E.filt.isin(['F158', 'F184', 'F213'])]

def cat(fs, cols):
    for k in range(3):
        try: return pq.ParquetFile(FS.open_input_file(f'stpubdata/roman/public/1054/L4/{fs}_cat.parquet'), pre_buffer=True).read(columns=cols).to_pandas()
        except OSError:
            if k == 2: raise

def one(j):
    fs, g = j; T = cat(fs, ['ra', 'dec', 'psf_flux', 'psf_flux_err', 'psf_flags', 'aper02_flux']); o = []
    for r in g.itertuples():
        a = L.loc[r.tid]; d = np.hypot((T.ra - a.ra) * np.cos(np.radians(a.dec)), T.dec - a.dec) * 3600; q = T.loc[d.idxmin()]
        if d.min() < 0.12 and q.psf_flux > 0:
            o.append(dict(tid=r.tid, plan=r.plan, filt=r.filt, t=r.t, fs=fs, sep=d.min(), m=ZP - 2.5 * np.log10(q.psf_flux), e=1.0857 * q.psf_flux_err / q.psf_flux, fl=q.psf_flags))
    return o

def offset(r):
    """median F213(AB) - Ks(Vega) of isolated VIRAC2 stars, Ks 14.5-16.5, within 72 arcsec, and its robust scatter"""
    a = L.loc[r.tid]; s = pyvo.dal.TAPService('https://archive.eso.org/tap_cat')
    V = s.run_sync(f"select ra,de,phot_ks_mean_mag as ks from safcat.VVVX_VIRAC_V2_SOURCES where 1=contains(point('',ra,de),circle('',{a.ra},{a.dec},0.02)) and ks_n_det>50").to_table().to_pandas()
    T = cat(r.fs, ['ra', 'dec', 'psf_flux']); T = T[(T.psf_flux > 0) & (np.hypot((T.ra - a.ra) * .88, T.dec - a.dec) < .022)]
    c = np.cos(np.radians(a.dec)) * 3600; tr = cKDTree(np.c_[T.ra * c, T.dec * 3600]); X = np.c_[V.ra * c, V.de * 3600]
    d, i = tr.query(X); sh = np.median((X - tr.data[i])[d < .3], 0); d, i = tr.query(X - sh); m = ZP - 2.5 * np.log10(T.psf_flux.values)
    iso = np.array([min([m[z] for z in q if z != j], default=99) > m[j] + 1.5 for j, q in zip(i, tr.query_ball_point(X - sh, 1.0))])
    o = (m[i] - V.ks)[(d < .15) & iso & V.ks.between(14.5, 16.5)]
    return dict(tid=r.tid, off=o.median(), sd=1.4826 * (o - o.median()).abs().median(), n=len(o), dra=sh[0], ddec=sh[1])

if __name__ == '__main__':
    with ThreadPoolExecutor(20) as ex: R = pd.DataFrame([x for y in ex.map(one, E.groupby('fs')) for x in y])
    R.to_csv('out/relaxed/new_absphot.csv', index=False)
    ref = R[(R.plan == 3) & (R.filt == 'F213')].drop_duplicates('tid')
    with ThreadPoolExecutor(7) as ex: O = pd.DataFrame(ex.map(offset, ref.itertuples()))
    O.to_csv('out/relaxed/new_ks_offset.csv', index=False); print(O.round(3).to_string(index=False))
    M = R[R.filt == 'F213'].groupby(['tid', 'plan']).m.median().unstack(); M['m213_table'] = L.m213; M['forced_dm'] = L.p5_F213; print(M.round(2))
    assert (M[5] - M.m213_table).abs().max() < 0.05, 'm213 is expected to be the plan 5 magnitude'
