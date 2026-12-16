# PSF width of bright isolated stars per exposure, program 1054 plans 1-5, from the L4 catalogs.
# Purpose: see the Oct 3 / Oct 8 / Oct 12 focus changes in our own data and check whether one
# falls inside plan 3 or plan 4. Every 6th exposure per (plan, filter, detector).
import os, numpy as np, pandas as pd, s3fs, pyarrow.parquet as pq
from concurrent.futures import ThreadPoolExecutor
B = '/home/jovyan/work/roman_gc'; ZP = 31.4
fs = s3fs.S3FileSystem(anon=True, default_cache_type='none')
O = pd.concat([pd.read_csv(f'{B}/obs_1054_plan{p}_all.csv') for p in range(1, 6)])
O = O[O.ma_table_name.str.startswith('IM')].sort_values('exposure_start_time')
O = O[O.groupby(['execution_plan', 'optical_element', 'detector']).cumcount() % 6 == 0]
C = ['ra', 'psf_flux', 'psf_flags', 'fwhm', 'fluxfrac_radius_50', 'aper01_flux', 'aper04_flux', 'nn_distance', 'is_extended', 'sharpness']
def one(r):
    try:
        with fs.open(f'stpubdata/roman/public/1054/L4/{r.fileSetName}_cat.parquet') as fh:
            T = pq.ParquetFile(fh).read(columns=C).to_pandas()
    except Exception as e:
        return None
    m = ZP - 2.5 * np.log10(T.psf_flux.clip(lower=1e-3))
    k = (T.psf_flags == 0) & (~T.is_extended.astype(bool)) & (m > 15.5) & (m < 18.5) & (T.nn_distance > 1.0) & (T.aper04_flux > 0)
    T = T[k]
    if len(T) < 30: return None
    return dict(plan=r.execution_plan, filt=r.optical_element, det=r.detector, t=r.exposure_start_time,
                fs=r.fileSetName, n=len(T), fwhm=T.fwhm.median(), r50=T.fluxfrac_radius_50.median(),
                ee=(T.aper01_flux / T.aper04_flux).median(), sharp=T.sharpness.median())
import resource, sys, time
R = []; t0 = time.time(); rows = list(O.itertuples())
with ThreadPoolExecutor(4) as ex:
    for i, x in enumerate(ex.map(one, rows)):
        if x: R.append(x)
        if i % 200 == 0:
            print(i, len(rows), len(R), f'{time.time()-t0:.0f}s', resource.getrusage(resource.RUSAGE_SELF).ru_maxrss // 1024, 'MB', flush=True)
R = pd.DataFrame(R); R.to_csv(f'{B}/lc/psf_vs_date.csv', index=False)
print(len(O), 'sampled,', len(R), 'measured')
R['day'] = R.t.str[5:10]
pd.set_option('display.width', 200); pd.set_option('display.max_rows', 300)
# normalise per detector+filter by its median over all dates, so detector PSF differences drop out
for col in ['fwhm', 'r50', 'ee']:
    R[col + '_rel'] = R[col] / R.groupby(['filt', 'det'])[col].transform('median')
print(R.groupby(['filt', 'plan', 'day']).agg(n=('n', 'size'), fwhm=('fwhm', 'median'), fwhm_rel=('fwhm_rel', 'median'),
      r50_rel=('r50_rel', 'median'), ee=('ee', 'median'), ee_rel=('ee_rel', 'median')).round(3))
# within-plan trend by hour
R['hr'] = R.t.str[:13]
for p in (3, 4):
    print(f'\nplan {p} by hour'); print(R[R.plan == p].groupby(['hr', 'filt']).agg(n=('n', 'size'), fwhm_rel=('fwhm_rel', 'median'), ee_rel=('ee_rel', 'median')).round(3))
