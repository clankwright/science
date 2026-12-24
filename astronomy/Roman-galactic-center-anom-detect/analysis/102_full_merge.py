"""Merge VVV history, level, catalogs, alerts and Skydex for the 327 stars -> data/full/vetted.csv
group: known (VSX, VIVACE or Gaia variable within 1") > reported (Skydex) > artifact risk (by eye) > old variable (VVV) > dip (below the
VVV level on a date, no rise above it) > open brightening (brightened, nothing against it; NOT proof of lensing) > no history fade / other fade"""
import os, json, numpy as np, pandas as pd
D = pd.read_csv('out/full_vet/class.csv'); X = {int(k) for k in json.load(open('out/full_vet/skydex.json'))}
def cone(k, n):
    p = f'out/full_vet/cones/star_{k}_{n}.tsv'
    if not os.path.exists(p): return None
    L = [l.split('\t') for l in open(p).read().splitlines() if l and l[0] != '#']
    if len(L) < 4: return []
    return [dict(zip([c.strip() for c in L[0]], [c.strip() for c in l])) for l in L[3:]]
for k in ('vsx', 'vivace'): assert cone(k, 1000), k + ' control star not found'
def best(k, n):
    r = cone(k, n)
    if r is None: return 'not checked'
    r = sorted((x for x in r if float(x['_r']) < 1), key=lambda x: float(x['_r']))
    return '' if not r else (f"{r[0]['Name']} {r[0]['Type']}" if k == 'vsx' else f"{r[0]['VIVACE']} {r[0]['Class']} {float(r[0]['Prob']):.2f}")
for k in ('vsx', 'vivace'): D[k] = [best(k, n) for n in D.n]
if os.path.exists('out/full_vet/cat_gaia.csv'):
    g = pd.read_csv('out/full_vet/cat_gaia.csv'); assert g[g.n == 1000].gaia_var.all(); D = D.merge(g, on='n', how='left')
else: D['gaia_var'] = np.nan
A = pd.read_csv('out/full_vet/alerts.csv'); D = D.merge(A[['n', 'alert', 'alert_sep']], on='n')
kn = ((D.vsx != '') & (D.vsx != 'not checked')) | ((D.vivace != '') & (D.vivace != 'not checked')) | (D.gaia_var == True)
eye = D.n.isin([132, 309]); up = D.dm213 < 0
D['group'] = np.select([kn, D.n.isin(X), eye, D.past == 'variable', D.level.isin(['below', 'both']), up, D.past == 'none'], ['known variable', 'already reported', 'artifact risk', 'varied in VVV', 'below VVV level', 'open brightening', 'fade, no history'], 'fade, other')
c = ['n', 'ra', 'dec', 'group', 'm213_oct7', 'dm213', 'dm184', 's', 'ks', 'sep', 'sd30', 'exc', 'past', 't7', 't19', 'level', 'vsx', 'vivace', 'gaia_var', 'alert', 'alert_sep']
D[c].round(5).to_csv('data/full/vetted.csv', index=False)
if __name__ == '__main__':
    print(pd.crosstab(D.group, np.where(up, 'brighter', 'fainter'), margins=True)); print('not checked', (D.vsx == 'not checked').sum(), (D.vivace == 'not checked').sum(), 'gaia', D.gaia_var.isna().sum())
    print('vsx', (~D.vsx.isin(['', 'not checked'])).sum(), 'vivace', (~D.vivace.isin(['', 'not checked'])).sum(), 'gaia', (D.gaia_var == True).sum())
    k = D[kn]; print(k[['n', 'dm213', 'dm184', 'past', 'vsx', 'vivace']].to_string())
    b = D[(D.group == 'open brightening')].assign(a=lambda x: np.minimum(-x.dm213, -x.dm184)).sort_values('a', ascending=False); print(len(b), 'open brightenings; > 1 mag:', (b.a > 1).sum(), '; with usable VVV history', (b.past != 'none').sum()); print(b[c[:9] + ['past', 't7', 't19', 'level', 'alert_sep']].head(30).round(3).to_string())
