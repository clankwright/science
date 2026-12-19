# VVV VIRAC2 Ks light curves (ESO TAP safcat.VVVX_VIRAC_V2_LC, 2010-2019) for the vetting targets with a
# VIRAC2 match and for a field reference sample; statistic = scatter of 30-day medians (bins with >= 3
# good detections), as used by Skydex, plus the largest 30-day-median excursion from the overall median.
import pyvo, pandas as pd, numpy as np, os, glob, time
from concurrent.futures import ThreadPoolExecutor
s = pyvo.dal.TAPService('https://archive.eso.org/tap_cat')
D = 'out/relaxed/vlc_parts'; os.makedirs(D, exist_ok=True)
T = pd.read_csv('out/relaxed/vet_targets.csv')
ids = T.v_sourceid.dropna().astype('int64').unique().tolist()
fp = 'out/relaxed/virac_field_ids.csv'
if not os.path.exists(fp):
    f = s.run_sync("select top 3000 sourceid, phot_ks_mean_mag from safcat.VVVX_VIRAC_V2_SOURCES where ks_n_det > 50 and phot_ks_mean_mag between 12 and 17.5 and 1=contains(point('',ra,de),circle('',266.4,-28.9,0.05))").to_table().to_pandas()
    f.to_csv(fp, index=False)
fid = pd.read_csv(fp).sourceid.astype('int64').tolist()
allids = ids + [i for i in fid if i not in set(ids)]
def q(i):
    p = f'{D}/{i:05d}.parquet'
    if os.path.exists(p): return
    chunk = allids[i:i + 60]
    for k in range(4):
        try:
            r = s.run_sync(f"select sourceid, mjdobs, mag, emag, phot_flag, ambiguous_match from safcat.VVVX_VIRAC_V2_LC where filter='Ks' and sourceid in ({','.join(map(str, chunk))})").to_table().to_pandas()
            r.to_parquet(p + '.tmp'); os.replace(p + '.tmp', p); return
        except Exception as e:
            print(i, 'retry', str(e)[:80], flush=True); time.sleep(10)
with ThreadPoolExecutor(4) as ex: list(ex.map(q, range(0, len(allids), 60)))
L = pd.concat([pd.read_parquet(p) for p in glob.glob(f'{D}/*.parquet')])
L = L[(L.phot_flag == 0) & (L.ambiguous_match == 0) & np.isfinite(L.mag)]
L['bin'] = (L.mjdobs // 30).astype(int)
B = L.groupby(['sourceid', 'bin']).mag.agg(['median', 'size']); B = B[B['size'] >= 3].reset_index()
st = B.groupby('sourceid')['median'].agg(sd30='std', nb='size', med='median', lo='min', hi='max').reset_index()
st['exc'] = np.maximum(st.med - st.lo, st.hi - st.med)
st['field'] = st.sourceid.isin(fid) & ~st.sourceid.isin(ids)
st.to_csv('out/relaxed/virac_lc_stats.csv', index=False); print('done', len(st), st.field.sum())
