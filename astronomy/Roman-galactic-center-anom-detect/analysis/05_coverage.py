# For random sky points in the footprint: which exposures cover them, in which filter, at what times?
import sys; sys.path.insert(0, '/home/jovyan/work/roman_gc')
import numpy as np, pandas as pd, known_asteroids as ka
from matplotlib.path import Path
rng = np.random.default_rng(0)
for plan in (3, 4, 5):
    a, polys = ka.load_footprints(plan); paths = [Path(p) for p in polys]
    ra = rng.uniform(265.5, 268.5, 300); dec = rng.uniform(-30.5, -27.8, 300)
    rows = []
    for x, y in zip(ra, dec):
        idx = [i for i, p in enumerate(paths) if p.contains_point((x, y))]
        if not idx: continue
        s = a.iloc[idx].sort_values('t')
        tt = (s.t.values - s.t.values[0]) * 24
        rows.append(dict(n=len(s), filts=''.join(sorted(set(f[1:3] for f in s.optical_element))),
                         span_h=tt[-1], groups=' '.join(f'{v:.2f}{f[1:3]}' for v, f in zip(tt, s.optical_element))))
    R = pd.DataFrame(rows)
    print(f'plan {plan}: covered {len(R)}/300; exposures per point', R.n.describe().round(1).to_dict())
    print(R.head(6).to_string())
