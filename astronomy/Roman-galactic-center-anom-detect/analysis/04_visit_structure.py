# How are exposures arranged? Per plan: filters per visit, exposures per pointing+filter,
# time gaps between repeat visits of the same pointing and detector.
import pandas as pd, numpy as np, sys
sys.path.insert(0, '/home/jovyan/work/roman_gc')
import known_asteroids as ka
for plan in (3, 4, 5):
    a, polys = ka.load_footprints(plan)
    a['filt'] = a.optical_element; a['ra_c'] = [q[:, 0].mean() for q in polys]; a['dec_c'] = [q[:, 1].mean() for q in polys]
    print('plan', plan, 'exposures', len(a), 'cols', [c for c in a.columns if c in ('visit', 'visit_id', 'observation', 'pass', 'segment', 'exposure', 'activity')])
    print(a.groupby('filt').size().to_string())
    d = a[a.detector == 'WFI01'].sort_values('t')
    d['ra_r'] = d.ra_c.round(2); d['dec_r'] = d.dec_c.round(2)
    g = d.groupby(['filt', 'ra_r', 'dec_r']).t.agg(['size', 'min', 'max'])
    g['span_h'] = (g['max'] - g['min']) * 24
    print('WFI01 pointings x filter:', len(g)); print(g['size'].value_counts().to_string()); print('span_h', g.span_h.describe().round(2).to_string())
    print(d[['fileSetName', 'filt', 't', 'ra_c', 'dec_c']].head(12).to_string())
