"""Build rnaas/roman_photometry.csv (the Zenodo table) from the outputs of 22_ml_vet.py, 23_ml_jdates.py and 62_batch_eval.py.
Usage: python analysis/77_photometry_csv.py [output, default rnaas/roman_photometry.csv]
"""
import os, sys, pandas as pd
from rpaths import W
def find(f): return next(p for p in (f'{W}/lc/{f}', f'out/lc/{f}', f'out/relaxed/{f}') if os.path.exists(p))
A = pd.concat([pd.read_csv(find('ml_vet_phot.csv')), pd.read_csv(find('ml_vet_phot_J_cand3.csv'))])
N1 = {'cand2': 'Candidate 1', 'cand3': 'Candidate 2', 'cand5': 'Candidate 3', 'KMT-1867': 'KMT-2026-BLG-1867', 'KMT-2105': 'KMT-2026-BLG-2105'}
# relaxed-pool stars are found by position, because a rerun can number them differently
POS = {'Candidate 4': (268.63926, -28.25534), 'Candidate 5': (266.17380, -29.21464), 'Candidate 6': (264.99535, -28.76947),
       'Candidate 7': (266.27648, -29.82689), 'Candidate 8': (266.81044, -27.59163), 'Candidate 9': (265.40538, -28.82965)}
T = pd.read_csv(find('vet_targets.csv')); R = pd.read_parquet(find('vet62_exposures.parquet')); o = [A.assign(object=A.target.map(N1))]
for k, (ra, de) in POS.items():
    d = ((T.ra - ra) * .87) ** 2 + (T.dec - de) ** 2; assert d.min() ** .5 * 3600 < 0.3, k; X = R[R.tid == T.tid[d.idxmin()]]
    if k[-1] in '789': X = X[X.filt != 'F062']      # too faint in F062 to use; not in the published table
    o.append(X.assign(object=k, method=X.method.map({'same': 'same_filter', 'color': 'color_pred'})))
# Candidates 10-12: stars dropped by the VVV cut, measured separately (80_dropped_four.py)
X = pd.read_csv('data/dropped_stars_photometry.csv'); X = X[X.filt != 'F062']; X['object'] = X.ra.map({266.81142: 'Candidate 10', 265.38028: 'Candidate 11', 265.67063: 'Candidate 12'})
X['method'] = X.method.map({'same': 'same_filter', 'color': 'color_pred'}).where(X.err > 0, 'reference')      # a single Oct 7 exposure is its own reference
o.append(X)
D = pd.concat(o).rename(columns={'t': 'mjd', 'filt': 'filter', 'fs': 'exposure', 'dm': 'dmag', 'err': 'dmag_err'})
D['k'] = D.object.map(lambda x: (not x.startswith('Cand'), int(x.split()[1]) if x.startswith('Cand') else 0)); D = D.sort_values(['k', 'object', 'mjd'])[['object', 'mjd', 'filter', 'exposure', 'dmag', 'dmag_err', 'method']]; D['mjd'] = D.mjd.round(6); D[['dmag', 'dmag_err']] = D[['dmag', 'dmag_err']].round(4)
D.to_csv(sys.argv[1] if len(sys.argv) > 1 else 'rnaas/roman_photometry.csv', index=False); print(len(D), 'rows')
