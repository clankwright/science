# VVV VIRAC2 30-day-median scatter for the 26 control stars (Skydex, ours, KMT), which lack a VIRAC id in
# vet_targets.csv: nearest VIRAC2 source within 0.5", then the same statistic as analysis/63_virac_lc.py.
import pyvo, pandas as pd, numpy as np
s = pyvo.dal.TAPService('https://archive.eso.org/tap_cat')
T = pd.read_csv('out/relaxed/vet_targets.csv'); C = T[T.grp != 'pool']
circ = ' or '.join(f"1=contains(point('',ra,de),circle('',{r.ra},{r.dec},{0.5/3600}))" for r in C.itertuples())
S = s.run_sync(f"select sourceid, ra, de, phot_ks_mean_mag, ks_n_det from safcat.VVVX_VIRAC_V2_SOURCES where {circ}").to_table().to_pandas()
m = []
for r in C.itertuples():
    d = np.hypot((S.ra - r.ra) * np.cos(np.radians(r.dec)), S.de - r.dec) * 3600
    if len(d) and d.min() < 0.5: j = d.idxmin(); m.append(dict(tid=r.tid, grp=r.grp, v_sourceid=int(S.sourceid[j]), vsep=d[j], ks=S.phot_ks_mean_mag[j]))
    else: m.append(dict(tid=r.tid, grp=r.grp))
M = pd.DataFrame(m); ids = M.v_sourceid.dropna().astype('int64').tolist()
L = s.run_sync(f"select sourceid, mjdobs, mag, phot_flag, ambiguous_match from safcat.VVVX_VIRAC_V2_LC where filter='Ks' and sourceid in ({','.join(map(str, ids))})").to_table().to_pandas()
L = L[(L.phot_flag == 0) & (L.ambiguous_match == 0) & np.isfinite(L.mag)]; L['bin'] = (L.mjdobs // 30).astype(int)
B = L.groupby(['sourceid', 'bin']).mag.agg(['median', 'size']); B = B[B['size'] >= 3].reset_index()
st = B.groupby('sourceid')['median'].agg(sd30='std', nb='size', med='median', lo='min', hi='max').reset_index()
st['exc'] = np.maximum(st.med - st.lo, st.hi - st.med)
M = M.merge(st[['sourceid', 'sd30', 'nb', 'exc']], left_on='v_sourceid', right_on='sourceid', how='left').drop(columns='sourceid')
M.to_csv('out/relaxed/controls_vlc.csv', index=False); print(M.round(3).to_string())
