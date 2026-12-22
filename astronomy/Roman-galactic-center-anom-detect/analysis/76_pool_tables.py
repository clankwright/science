"""Steps between the relaxed-pool scripts 58-67 that were first done by hand. Usage: python analysis/76_pool_tables.py STAGE
  restore  unpack the stored tables of data/selection_inputs/ into out/relaxed, to rerun 'targets', 65 and 'short' without
           the ~3 h of image photometry (61) and the VVV queries (59, 63, 64); vet62_exposures holds only the
           92 short-listed stars, enough for 69 to 73. Existing files are kept
  pool     after 58: $ROMAN_GC_WORK/lc/relaxed_pool.parquet -> out/relaxed/relaxed_pool_02.csv (|dm| >= 0.2, |ddm| < 0.05 + 3e)
  targets  after 60: pool_vvv.csv -> vet_targets.csv (also copied to $ROMAN_GC_WORK/lc for 61): |dm| >= 0.3 and either no VIRAC2
           source within 0.5", or a VIRAC2 source that is quiet (vpct < 70) or has under 50 detections and whose Ks + 1.85
           is within 0.5 mag of F213 ON OCT 19; plus the 26 control stars of data/controls.csv.
           KNOWN FLAW, kept because the published candidates come from it: m213 is the Oct 19 magnitude, so a star that sat
           at its VVV level on Oct 7 and changed by over 0.5 mag was dropped. --oct7 keeps stars matching VVV on either date.
  nfl      after 61 (plan 5 run with MASK_AP=0): flagged pixels in the Oct 19 F213 aperture -> vet_p5_nfl.csv
  vlc      after 63: virac_lc_stats.csv -> vet_targets_vlc.csv; also copies vet62_* from $ROMAN_GC_WORK/lc
  short    after 65: vet_shortlist.csv -> vet_shortlist_pool.csv (pool stars; 'known' = control star within 0.5")
"""
import glob, os, shutil, sys, numpy as np, pandas as pd
from rpaths import W
R = 'out/relaxed'; os.makedirs(R, exist_ok=True); stage = sys.argv[1]
if stage == 'restore':
    for p in sorted(glob.glob('data/selection_inputs/*.parquet')):
        f = os.path.basename(p)[:-8]; o = f'{R}/{f}.parquet' if f == 'vet62_exposures' else f'{R}/{f}.csv'
        if os.path.exists(o): print('kept existing', o); continue
        shutil.copy(p, o) if o.endswith('.parquet') else pd.read_parquet(p).to_csv(o, index=False); print('wrote', o)
elif stage == 'pool':
    M = pd.read_parquet(f'{W}/lc/relaxed_pool.parquet'); M = M[(M.ddm.abs() < 0.05 + 3 * M.e) & (M.dm213.abs() >= 0.2)]; M.to_csv(f'{R}/relaxed_pool_02.csv', index=False); print(len(M))
elif stage == 'targets':
    V = pd.read_csv(f'{R}/pool_vvv.csv'); d5 = V.m213 - (V.v_phot_ks_mean_mag + 1.85); near = d5.abs() < 0.5
    if '--oct7' in sys.argv: near |= (d5 - V.dm213).abs() < 0.5
    k = (V.dm213.abs() >= 0.3) & (V.v_sourceid.isna() | (((V.vpct < 70) | (V.v_ks_n_det < 50)) & near))
    T = pd.concat([V[k][['ra', 'dec', 'm213', 'dm213', 'dm184', 'n3', 'fl', 'vpct', 'v_sourceid']].assign(grp='pool'), pd.read_csv('data/controls.csv')], ignore_index=True); T['tid'] = np.arange(len(T))
    T.to_csv(f'{R}/vet_targets.csv', index=False); shutil.copy(f'{R}/vet_targets.csv', f'{W}/lc/vet_targets.csv'); print(k.sum(), 'pool stars', len(T) - k.sum(), 'controls')
elif stage == 'nfl':
    V = f'{W}/vet61'; E = pd.read_csv(f'{V}/exposures.csv'); P = pd.read_parquet(f'{V}/positions.parquet'); P = P[P.kind == 't0'].set_index('pid').id; o = []
    for fs in E[(E.plan == 5) & (E.filt == 'F213')].fs:
        if os.path.exists(f'{V}/{fs}.parquet'):
            X = pd.read_parquet(f'{V}/{fs}.parquet')
            if len(X): X = X[X.pid.isin(P.index) & (X.nfl >= 0)]; o.append(pd.DataFrame(dict(tid=P[X.pid].values, nfl=X.nfl.values)))
    pd.concat(o).groupby('tid').nfl.max().reset_index().to_csv(f'{R}/vet_p5_nfl.csv', index=False)
elif stage == 'vlc':
    T = pd.read_csv(f'{R}/vet_targets.csv'); L = pd.read_csv(f'{R}/virac_lc_stats.csv'); T.merge(L, left_on='v_sourceid', right_on='sourceid', how='left')[['tid', 'sd30', 'nb', 'exc']].to_csv(f'{R}/vet_targets_vlc.csv', index=False)
    for f in ('vet62_summary.csv', 'vet62_exposures.parquet'):
        if os.path.exists(f'{W}/lc/{f}'): shutil.copy(f'{W}/lc/{f}', f'{R}/{f}')
elif stage == 'short':
    S = pd.read_csv(f'{R}/vet_shortlist.csv'); S = S[S.grp == 'pool']; C = pd.read_csv('data/controls.csv')
    d = np.hypot((S.ra.values[:, None] - C.ra.values) * np.cos(np.radians(S.dec.values))[:, None], S.dec.values[:, None] - C.dec.values) * 3600
    S = S.assign(known=np.where(d.min(1) < 0.5, C.grp.values[d.argmin(1)], None)); S.to_csv(f'{R}/vet_shortlist_pool.csv', index=False); print(len(S), 'stars,', S.known.isna().sum(), 'new')
else: sys.exit(__doc__)
