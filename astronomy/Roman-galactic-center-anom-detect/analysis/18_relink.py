# Re-link plan 3 (Oct 7) unknown tracklets to plan 4 (Oct 12) unknown tracklets with the cleaned
# candidate lists (line veto applied, tightened known-asteroid identification), then fit orbits.
# False-link control: repeat with plan 4 positions shifted by a fixed offset (true links broken,
# tracklet density and motions kept) and count how many links and good orbit fits survive.
# Output: roman_gc/relink_links.csv, relink_control.csv
import sys, time
sys.path.insert(0, '/home/jovyan/work/roman_gc')
import numpy as np, pandas as pd
from link import *

W = '/home/jovyan/work/roman_gc'
RMS_OK = 0.3          # arcsec, orbit fit residual for an accepted link
t0 = time.time()


def is_known(C):
    s = C.id_sep.fillna(999); r = C.id_motion_resid.fillna(999)
    return (C.id_name.fillna('') != '') & ((s <= 2.0) | ((s <= 15.0) & (r <= 0.2)))


def load(name):
    C = pd.read_csv(f'{W}/{name}_candidates_all.csv')
    C['known2'] = is_known(C); C['src'] = name
    return C


P3 = load('plan3_F062'); P4 = pd.concat([load('plan4_F106'), load('plan4_F129')], ignore_index=True)
for nm, C in (('plan3', P3), ('plan4', P4)):
    print(nm, 'all', len(C), 'known(old)', int(C.known.sum()) if 'known' in C else '-', 'known(new)', int(C.known2.sum()),
          'line', int(C.line.sum()), 'unknown clean', int((~C.known2 & ~C.line).sum()),
          'tier A', int((~C.known2 & ~C.line & C.tier.str.startswith('A')).sum()), flush=True)
U3 = P3[~P3.known2 & ~P3.line].copy(); U4 = P4[~P4.known2 & ~P4.line].copy()


def run(U3, U4, tag):
    L = link(U3, U4, pos_tol_as=20.0, vel_tol=0.08)
    if not len(L): return pd.DataFrame()
    rows = []
    for _, l in L.iterrows():
        a, b = U3.loc[l.i], U4.loc[l.j]
        best = fit_link(a, b)
        rms = best[1] if best is not None else np.nan
        el = orbit_elements(best[0]) if best is not None else {}
        rows.append(dict(tag=tag, i=l.i, j=l.j, src_j=b.src, tierA=a.tier, tierB=b.tier, magA=a.get('mag', np.nan),
                         magB=b.get('mag', np.nan), dpos=l.dpos, dvel=l.dvel, rms=rms,
                         **({'orb_' + k: v for k, v in el.items()} if isinstance(el, dict) else {})))
    return pd.DataFrame(rows)


R = run(U3, U4, 'real')
R.to_csv(f'{W}/relink_links.csv', index=False)
print('REAL links', len(R), ' rms<%.1f: %d' % (RMS_OK, int((R.rms < RMS_OK).sum()) if len(R) else 0), f'{time.time() - t0:.0f}s', flush=True)
if len(R): print(R.sort_values('rms').head(20).round(3).to_string(), flush=True)

# control: shift plan 4 by 6' in 8 directions (well beyond the 20" link tolerance and typical orbit errors)
C = []
for k, ang in enumerate(np.arange(0, 360, 45)):
    S = U4.copy(); off = 0.1; dra = off * np.sin(np.radians(ang)) / np.cos(np.radians(S.dec1)); dde = off * np.cos(np.radians(ang))
    for c in ('ra1', 'ra2'): S[c] = S[c] + dra
    for c in ('dec1', 'dec2'): S[c] = S[c] + dde
    if 'ra3' in S:
        S['ra3'] = S['ra3'] + dra; S['dec3'] = S['dec3'] + dde
    r = run(U3, S, f'shift{int(ang)}')
    n = len(r); g = int((r.rms < RMS_OK).sum()) if n else 0
    print(f'CONTROL shift {ang:3.0f} deg: links {n}  rms<{RMS_OK}: {g}  {time.time() - t0:.0f}s', flush=True)
    C.append(r)
C = pd.concat(C, ignore_index=True) if C else pd.DataFrame()
C.to_csv(f'{W}/relink_control.csv', index=False)
print('DONE', f'{time.time() - t0:.0f}s', flush=True)
