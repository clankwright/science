"""Score search 2 (output of 95): final cuts as fixed in the pilot (S/N > 8 in both filters, same sign, chi2 < 1.5 + (0.015 S/N)^2, fewer than
4 other matches within 150 px; clumps matter only for weak ones, so S/N > 20 is exempt: the control has none there), same-night control and fakes on the check detectors, known stars, one row per star.
Usage: python 96_full_score.py DIR JOBS [OUT.csv]"""
import glob, json, os, sys, warnings, numpy as np, pandas as pd
from scipy.spatial import cKDTree
warnings.filterwarnings('ignore'); lim = lambda sn: 1.5 + (.015 * np.abs(sn)) ** 2; D, J = sys.argv[1], pd.read_csv(sys.argv[2]).set_index('job'); P, F, I = [], [], []
for p in sorted(glob.glob(f'{D}/*_pairs.csv')):
    j = int(os.path.basename(p).split('_')[0]); m = pd.read_csv(p, keep_default_na=False, na_values=['', 'nan'])         # the run name 'null' must not be read as missing
    for k, q in m.groupby('run'): s = q[np.sign(q.sn) == np.sign(q.sn_2)]; q = q.assign(nb=0); q.loc[s.index, 'nb'] = [len(z) - 1 for z in cKDTree(s[['x', 'y']]).query_ball_point(s[['x', 'y']], 150)]; P.append(q)
    I.append(json.load(open(f'{D}/{j}_info.json'))); f = f'{D}/{j}_fakes.csv'
    if os.path.exists(f): F.append(pd.read_csv(f).assign(job=j))
P = pd.concat(P, ignore_index=True); I = pd.DataFrame(I); P['s'] = np.minimum(P.sn.abs(), P.sn_2.abs()); P['same'] = np.sign(P.sn) == np.sign(P.sn_2); P['clean'] = (P.chi2 < lim(P.sn)) & (P.chi2_2 < lim(P.sn_2)) & ((P.nb < 4) | (P.s > 20)); F = pd.concat(F, ignore_index=True) if F else None
ck = set(F.job) if F is not None else set(); print(len(I), 'detectors,', len(ck), 'with fakes and control; CPU s per detector', I.sec.median(), '; errors', int(I.errors.map(len).sum()))
if F is not None:
    F = F[F.in213 & F.in184 & (F.sn213_real == 0)]; mid = (F.kind == 'star') & F.m213.between(17.5, 18.5)
    for a in (6, 7, 8, 10):
        n = lambda k, s=True: int(((P.run == k) & P.clean & (P.same == s) & (P.s > a) & P.job.isin(ck)).sum()); F['ok'] = (np.minimum(F.sn213_fake.abs(), F.sn184_fake.abs()) > a) & (F.chi213_fake < lim(F.sn213_fake)) & (F.chi184_fake < lim(F.sn184_fake)) & (np.sign(F.sn213_fake) == np.sign(F.f213))
        print(f'  S/N > {a}: check detectors: real {n("real")}, null {n("null")}, real opposite sign {n("real", False)}; fakes F213 17.5-18.5:', ', '.join(f'{b} mag {F.ok[mid & (F.dm.abs() == b)].mean():.2f}' for b in (.2, .3, .5, 1)))
        if a == 8:
            z = F[F.kind == 'star']; print(z.assign(mag=np.floor(z.m213), adm=z.dm.abs()).pivot_table(index='mag', columns='adm', values='ok').round(2).to_string())
            pj = P[P.clean & P.same & (P.s > 8)].groupby(['job', 'run']).size().unstack(fill_value=0); print('per check detector:', {int(j): tuple(int(pj.get(k, pd.Series(dtype=int)).get(j, 0)) for k in ('real', 'null')) for j in sorted(ck)} if len(ck) < 60 else '', '(real, null)')
            print('usable area', I[[c for c in I if c.startswith('area')]].median().round(2).to_dict())
q = P[(P.run == 'real') & P.clean & P.same & (P.s > 8)].copy(); q['dm213'] = -2.5 * np.log10((1 + q.flux / q.base.clip(1e-3)).clip(.01)); q['dm184'] = -2.5 * np.log10((1 + q.flux_2 / q.base_2.clip(1e-3)).clip(.01)); q['m213_oct7'] = q.zp - 2.5 * np.log10(q.base.clip(1e-3)); q['m184_oct7'] = q.zp_2 - 2.5 * np.log10(q.base_2.clip(1e-3))
c = np.cos(np.radians(q.dec.median())); q = q.sort_values('s', ascending=False).reset_index(drop=True); t = cKDTree(np.c_[q.ra * c, q.dec] * 3600); keep = np.ones(len(q), bool)
for i, z in enumerate(t.query_ball_point(t.data, .15)):
    if any(k < i for k in z): keep[i] = False
u = q[keep]; print('changes at S/N > 8:', len(q), 'detections,', len(u), 'separate stars; brighter', int((u.sn > 0).sum()), 'fainter', int((u.sn < 0).sum()))
S = pd.read_csv('data/shortlist.csv'); from matplotlib.path import Path
R = P[(P.run == 'real') & P.same]; tr = cKDTree(np.c_[R.ra * c, R.dec] * 3600); done = [Path(np.array(p.split(), float).reshape(-1, 2)) for p in J.poly[J.index.isin(I.job)]]; g = [any(p.contains_point((a, b)) for p in done) for a, b in zip(S.ra, S.dec)]; S = S[g]; d, j = tr.query(np.c_[S.ra * c, S.dec] * 3600); S['sep'] = d; hit = R.iloc[j].reset_index(drop=True); S = S.reset_index(drop=True); S['s'] = np.where(S.sep < .15, hit.s, 0); S['clean'] = (S.sep < .15) & hit['clean']
print('short-list stars in the area:', len(S), '; seen at S/N > 6', int((S.s > 6).sum()), '; pass final cuts', int(((S.s > 8) & S.clean).sum())); print(S[['tid', 'm213', 'p5_F213', 'sep', 's', 'clean']].round(2).to_string() if len(S) < 12 else '')
if len(sys.argv) > 3: u.drop(columns=['run', 'same', 'clean']).to_csv(sys.argv[3], index=False)
