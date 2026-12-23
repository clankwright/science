"""Combine the per-candidate centroid results of 83 into out/checks/centroids.csv and draw the stamps
(columns per filter: Oct 7 matched to Oct 19, Oct 19, difference; red = brighter on Oct 19)."""
import glob, numpy as np, pandas as pd, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
T = pd.concat([pd.read_csv(p) for p in glob.glob('out/checks/centroid_stamps/*.csv')]).sort_values(['filt', 'cand'], ascending=[False, True]); T.to_csv('out/checks/centroids.csv', index=False)
T['off'] = np.hypot(T.dE, T.dN); print(T[['cand', 'filt', 'dmag', 'n_comp', 'dE', 'eE', 'dN', 'eN', 'off', 'p_comp', 'off_faint', 'f_p', 'resid_1_3arcsec']].round(3).to_string())
for f, t in T.groupby('filt'):
    print(f, 'median offset from the catalog', round(t.off.median(), 3), 'from the star itself', round(t.off_faint.median(), 3), 'max', round(t.off_faint.max(), 3), '; mean offset E %.4f +- %.4f N %.4f +- %.4f' % (t.dE.mean(), t.dE.std() / len(t) ** .5, t.dN.mean(), t.dN.std() / len(t) ** .5), '; share of comparison stars further off, lowest', t.p_comp.min())
fig, ax = plt.subplots(12, 6, figsize=(9, 18.5))
for n in range(1, 13):
    for k, f in enumerate(('F213', 'F184')):
        z = np.load(f'out/checks/centroid_stamps/{n}_{f}.npz')
        for j, q in enumerate('ABD'):
            a = ax[n - 1, 3 * k + j]; d = q == 'D'; m = np.nanmax(np.abs(z['D'][22:29, 22:29])) if d else np.nanmax(z['B'][20:31, 20:31]); a.imshow(z[q][8:43, 8:43], origin='lower', cmap='RdBu_r' if d else 'gray', vmin=-m if d else 0, vmax=m)
            a.set_xticks([]); a.set_yticks([]); a.set_title(f'{n} {f} ' + dict(A='Oct 7', B='Oct 19', D='difference')[q], fontsize=7)
fig.tight_layout(); fig.savefig('out/checks/centroid_stamps.png', dpi=75)
