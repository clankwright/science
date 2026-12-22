"""Point-lens fits of Candidates 2 and 3 with the Euclid March 2025 point (74_euclid_baseline.py) added as a baseline date.
Same model, grid and photometry as 30_ml_note_fig.py. Euclid error = scatter of comparison stars + 0.02 mag for the band difference.
Usage: python analysis/78_euclid_fit.py
"""
import glob, numpy as np, pandas as pd
from rpaths import src
exec(open(src('30_ml_note_fig.py')).read().split('\nres = {}')[0].replace("os.makedirs(OUT, exist_ok=True)", ""))
E = pd.concat([pd.read_csv(f) for f in glob.glob('out/archive_check/euclid_baseline*.csv')]).drop_duplicates(['target', 'model']); E = E[E.model == 'F062+F106+F158'].set_index('target')
for lab, tg, t in (('Candidate 2', 'cand3', 60757.52), ('Candidate 3', 'cand5', 60758.21)):
    S = P[P.target == tg][['t', 'dm', 'e']]; r = E.loc[lab]; S2 = pd.concat([S, pd.DataFrame(dict(t=[t], dm=[r.dVIS], e=[np.hypot(r.err, .02)]))])
    for nm, X in (('Roman only', S), ('with Euclid', S2)):
        b, c2, c0, g, n = fit(X); m = 10 ** (-0.4 * (b['c'])); base = np.array([((X.dm.values - mag(X.t.values, *q)) / X.e.values ** 2).sum() / (1 / X.e.values ** 2).sum() for q in b['ok'][np.random.default_rng(1).choice(len(b['ok']), min(3000, len(b['ok'])))]])
        print(f"{lab} {nm}: n={n} chi2={c2:.1f} const={c0:.0f} t0={b['t0']:.1f} ({g['t0'][0]:.1f}-{g['t0'][1]:.1f}) tE={b['tE']:.0f} ({g['tE'][0]:.0f}-{g['tE'][1]:.0f}) u0={b['u0']:.3f} fs={b['fs']:.2f} baseline flux/Oct 7 {m:.2f} ({10 ** (-0.4 * base.max()):.2f}-{10 ** (-0.4 * base.min()):.2f})", flush=True)
    print(f'   Euclid flux relative to Oct 7: {10 ** (-0.4 * r.dVIS):.2f}')
