"""Point-lens fits of the strongest new relaxed-pool stars to the Roman photometry plus the VVV level.
Roman points: mean change per (date, filter), error = max(median error / sqrt(n), 0.01) as in 30_ml_note_fig.py.
Oct 12: the color prediction of 62_batch_eval.py fails for stars reddened unlike their neighbors, in a fixed pattern:
over 1,984 well-measured pool stars dm158 = S + 0.355 (dm129 - dm158), scatter 0.037 mag. S, the change free of that
color term, is the Oct 12 point; error = 0.04 mag, 30% of the correction and the photometric errors in quadrature.
VVV (2010-2019) enters as a baseline flux relative to Oct 7: VIRAC2 mean Ks where the star is a good VIRAC2 source,
otherwise the forced photometry of 71_vvv_forced.py; it is a flux constraint, so faint non-detections count too.
Three models, one flux scale (Oct 7 = 1): F(t) = Fb [1 + fs (A(u) - 1)], Fb fixed by linear least squares per grid point.
  free   baseline free (what the note does)
  vvv    baseline tied to the VVV level
  const  no change
Also tests the sign: a lens only brightens, so every Roman flux must be >= the VVV baseline ('dip' = lowest Roman flux
minus VVV level, in sigma and mag). Output: out/relaxed/new11_fits.csv, new11_fits.png
"""
import os, sys, numpy as np, pandas as pd
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from concurrent.futures import ProcessPoolExecutor
os.environ.setdefault('OMP_NUM_THREADS', '1')
L = pd.read_csv('out/relaxed/vet_shortlist_pool.csv'); L = L[L.known.isna() & (L.p5_F213.abs() >= 0.5)].set_index('tid')
E = pd.read_parquet('out/relaxed/vet62_exposures.parquet'); E0 = E[E.tid.isin(L.index)]; E = E[E.tid.isin(L.index) & (E.filt.isin(['F184', 'F213', 'F158']) | E.tid.isin([5867, 6173]) & (E.filt == 'F062'))]
P = E.groupby(['tid', 'plan', 'filt']).agg(t=('t', 'mean'), dm=('dm', 'mean'), n=('dm', 'size'), err=('err', 'median')).reset_index()
P['e'] = np.maximum(P.err / np.sqrt(P.n), 0.01); W = E0[E0.plan == 4].groupby(['tid', 'filt']).agg(t=('t', 'mean'), dm=('dm', 'mean'), err=('err', 'median'), n=('dm', 'size'))
for i in P.index[P.plan == 4]:
    a, b = W.loc[(P.tid[i], 'F158')], W.loc[(P.tid[i], 'F129')]; c = 0.355 * (b.dm - a.dm); eb = min(b.err / np.sqrt(b.n), 0.3)
    P.loc[i, ['dm', 'e']] = a.dm - c, np.sqrt(0.04 ** 2 + (0.3 * c) ** 2 + (1.355 * a.err / np.sqrt(a.n)) ** 2 + (0.355 * eb) ** 2)
AP = pd.read_csv('out/relaxed/new_absphot.csv'); AP = AP[AP.filt == 'F213'].groupby(['tid', 'plan']).m.median().unstack()
OFF = pd.read_csv('out/relaxed/new_ks_offset.csv').set_index('tid')
VIR = {2022: 16.12, 6173: 15.20}      # VIRAC2 mean Ks of the two stars with a good source (0.07", 0.1"); others: forced photometry
t0g = np.r_[np.arange(61200, 61310, 2.), np.arange(61310, 61345, .2), np.arange(61345, 61420.1, 2.)]; tEg = np.geomspace(1, 300, 45); u0g = np.geomspace(0.003, 1.5, 36); fsg = np.array([.05, .1, .2, .3, .45, .6, .8, 1.])

def vvv(t):
    if t in VIR: return 10 ** (-0.4 * (VIR[t] + OFF.off[t] - AP.loc[t, 3])), None, 'VIRAC2'
    p = 'out/relaxed/vvv_forced_summary.csv'
    if os.path.exists(p):
        S = pd.read_csv(p).set_index('tid')
        if t in S.index: r = S.loc[t]; return r.f_vvv_over_oct7, np.hypot(r.stat, max(r.comp_rms, .1)), 'forced'
    return None, None, 'none'

def fit(t):
    S = P[P.tid == t]; x = S.t.values; y = 10 ** (-0.4 * S.dm.values); e = y * S.e.values * 0.921
    fv, ev, src = vvv(t)
    if fv is not None and ev is None: ev = fv * 0.921 * OFF.sd[t]
    TE, U0, FS = np.meshgrid(tEg, u0g, fsg, indexing='ij'); out = dict(tid=t, n=len(x), vsrc=src, fvvv=fv, evvv=ev)
    k0 = np.average(y, weights=1 / e ** 2); out['chi2_const'] = (((y - k0) / e) ** 2).sum(); B = {}
    for mode in ['free', 'vvv'] if fv is not None else ['free']:
        yy, ee = (np.r_[y, fv], np.r_[e, ev]) if mode == 'vvv' else (y, e); best = (1e99,); G = []
        for t0 in t0g:
            u2 = U0[..., None] ** 2 + ((x - t0) / TE[..., None]) ** 2; m = 1 + FS[..., None] * ((u2 + 2) / np.sqrt(u2 * (u2 + 4)) - 1)
            if mode == 'vvv': m = np.concatenate([m, np.ones(m.shape[:-1] + (1,))], -1)
            w = 1 / ee ** 2; b = (m * yy * w).sum(-1) / (m * m * w).sum(-1); c = (((yy - b[..., None] * m) ** 2) * w).sum(-1)
            G.append(c); i = np.unravel_index(c.argmin(), c.shape)
            if c[i] < best[0]: best = (c[i], t0, TE[i], U0[i], FS[i], b[i])
        G = np.array(G); ok = G < best[0] + 4; r = np.where(ok.any((1, 2, 3)))[0]; q = np.where(ok.any((0, 2, 3)))[0]; z = np.where(ok.any((0, 1, 3)))[0]
        out.update({f'chi2_{mode}': best[0], f't0_{mode}': best[1], f't0_lo_{mode}': t0g[r[0]], f't0_hi_{mode}': t0g[r[-1]], f'tE_lo_{mode}': tEg[q[0]], f'tE_hi_{mode}': tEg[q[-1]], f'u0_lo_{mode}': u0g[z[0]], f'u0_hi_{mode}': u0g[z[-1]], f'base_{mode}': best[5]}); B[mode] = best
    lo = S.groupby('plan').apply(lambda g: np.average(10 ** (-0.4 * g.dm), weights=1 / g.e ** 2), include_groups=False); out['fmin'] = lo.min(); out['fmax'] = lo.max(); out['oct12'] = lo.get(4)
    if fv is not None: out['dip_sig'] = (fv - lo.min()) / np.hypot(ev, .03 * lo.min()); out['dip_mag'] = 2.5 * np.log10(fv / lo.min()) if fv > 0 else np.nan
    return out, B

if __name__ == '__main__':
    with ProcessPoolExecutor(4) as ex: R = list(ex.map(fit, L.index))
    D = pd.DataFrame([r[0] for r in R]); D.to_csv('out/relaxed/new11_fits.csv', index=False); pd.set_option('display.width', 250); print(D.round(2).T.to_string())
    col = {'F062': '#3b5bdb', 'F158': '#f76707', 'F184': '#e03131', 'F213': '#862e9c'}; fig, ax = plt.subplots(3, 5, figsize=(16, 9)); ax = ax.ravel()
    for a, (o, B) in zip(ax, R):
        t = o['tid']; tt = np.linspace(61300, 61345, 500)
        for mode, ls in (('free', '0.6'), ('vvv', 'k')):
            if mode in B: c2, t0, tE, u0, fs, b = B[mode]; u2 = u0 ** 2 + ((tt - t0) / tE) ** 2; a.plot(tt - 61314, b * (1 + fs * ((u2 + 2) / np.sqrt(u2 * (u2 + 4)) - 1)), color=ls, lw=1, label=f'lens, baseline {mode}')
        for f, g in P[P.tid == t].groupby('filt'): fl = 10 ** (-0.4 * g.dm); a.errorbar(g.t - 61314, fl, fl * .921 * g.e, fmt='o', ms=4, color=col[f], label=f)
        if o['fvvv'] is not None: a.axhspan(o['fvvv'] - o['evvv'], o['fvvv'] + o['evvv'], color='#0ca678', alpha=.2, label=f'VVV 2010-19 ({o["vsrc"]})')
        a.set_title(f'tid {t}   F213 Oct 7 = {AP.loc[t, 3]:.2f}', fontsize=9); a.set_xlim(-10, 28); a.set_ylim(0, 1.25 * max(o['fmax'], 1, o['fvvv'] or 0)); a.legend(fontsize=5.5)
    for a in ax[len(R):]: a.axis('off')
    fig.supxlabel('Days since 2026 Oct 1 (UT)'); fig.supylabel('Flux relative to Oct 7'); fig.tight_layout(rect=(0.015, 0.015, 1, 1)); fig.savefig('out/relaxed/new11_fits.png', dpi=110)
