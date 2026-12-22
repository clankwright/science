"""Single-lens fits and the figure for the microlensing research note (2026-12-13).

Input: rnaas/roman_photometry.csv, the published per-exposure photometry (built by 77_photometry_csv.py).
Points: mean change per (date, filter); error = max(median per-exposure error / sqrt(n), 0.01 mag floor).
Model: dm = c - 2.5 log10(fs A(u) + 1 - fs), u^2 = u0^2 + ((t - t0)/tE)^2, c free (plan 3 need not be baseline).
Grid over t0, tE, u0, fs; c solved per grid point. Reports best chi2 and ranges with dchi2 < 4.
Usage: python analysis/30_ml_note_fig.py [outdir]
"""
import sys, os
import numpy as np, pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

OUT = sys.argv[1] if len(sys.argv) > 1 else 'rnaas'
os.makedirs(OUT, exist_ok=True)
MJD_OCT1 = 61314.0

KEY = {'Candidate 1': 'cand2', 'Candidate 2': 'cand3', 'Candidate 3': 'cand5', 'Candidate 4': 't5867', 'Candidate 5': 't3825', 'Candidate 6': 't6173',
       'Candidate 7': 't3006', 'Candidate 8': 't5498', 'Candidate 9': 't628', 'Candidate 10': 'd2', 'Candidate 11': 'd0', 'Candidate 12': 'd1', 'KMT-2026-BLG-1867': 'KMT-1867', 'KMT-2026-BLG-2105': 'KMT-2105'}
d = pd.read_csv('rnaas/roman_photometry.csv').rename(columns={'mjd': 't', 'filter': 'filt', 'dmag': 'dm', 'dmag_err': 'err'})
d['target'] = d.object.map(KEY); d['plan'] = d.exposure.str[7].astype(int)      # r01054<plan>...
P = (d.groupby(['target', 'plan', 'filt'])
       .agg(t=('t', 'mean'), dm=('dm', 'mean'), n=('dm', 'size'), err=('err', 'median')).reset_index())
P['e'] = np.maximum(P.err / np.sqrt(P.n), 0.01)
# Candidates 7-12: Oct 12 = F158 corrected for the color term of 73_new11_fit.py (dm158 - 0.355 (dm129 - dm158)); F106/F129 dropped
for tg in ['t3006', 't5498', 't628', 'd2', 'd0', 'd1']:
    k = P.target == tg; a, b = (P[k & (P.plan == 4) & (P.filt == f)].iloc[0] for f in ('F158', 'F129')); c = 0.355 * (b.dm - a.dm)
    P.loc[a.name, ['dm', 'e']] = a.dm - c, np.sqrt(0.04 ** 2 + (0.3 * c) ** 2 + (1.355 * a.err / np.sqrt(a.n)) ** 2 + (0.355 * b.err / np.sqrt(b.n)) ** 2)
    P = P[~(k & P.filt.isin(['F062', 'F106', 'F129']))]

t0g = np.arange(61290, 61420.1, 0.5)
tEg = np.geomspace(2, 400, 60)
u0g = np.geomspace(0.005, 2, 50)
fsg = np.linspace(0.05, 1, 20)


def mag(t, t0, tE, u0, fs):
    u = np.sqrt(u0 ** 2 + ((t - t0) / tE) ** 2)
    A = (u ** 2 + 2) / (u * np.sqrt(u ** 2 + 4))
    return -2.5 * np.log10(fs * A + 1 - fs)


def fit(S):
    t, y, e = S.t.values, S.dm.values, S.e.values
    w = 1 / e ** 2
    T0, TE, U0, FS = np.meshgrid(t0g, tEg, u0g, fsg, indexing='ij')
    chi = np.empty(T0.shape)
    for i in range(len(t0g)):          # chunk over t0 to keep memory small
        m = mag(t[None, None, None, :], T0[i][..., None], TE[i][..., None], U0[i][..., None], FS[i][..., None])
        c = ((y - m) * w).sum(-1) / w.sum()
        chi[i] = (((y - m - c[..., None]) ** 2) * w).sum(-1)
    k = np.unravel_index(np.argmin(chi), chi.shape)
    ok = chi < chi[k] + 4
    best = dict(t0=t0g[k[0]], tE=tEg[k[1]], u0=u0g[k[2]], fs=fsg[k[3]])
    m = mag(t, **best); best['w'] = (t, y, w); best['c'] = ((y - m) * w).sum() / w.sum()
    const = (((y - (y * w).sum() / w.sum()) ** 2) * w).sum()
    rng = dict(t0=(T0[ok].min(), T0[ok].max()), tE=(TE[ok].min(), TE[ok].max()), u0=(U0[ok].min(), U0[ok].max()))
    best['ok'] = np.column_stack([T0[ok], TE[ok], U0[ok], FS[ok]])
    return best, chi[k], const, rng, len(t)


res = {}
for tg in ['cand2', 'cand3', 'cand5', 't5867', 't3825', 't6173', 't3006', 't5498', 't628', 'd2', 'd0', 'd1', 'KMT-1867', 'KMT-2105']:
    res[tg] = fit(P[P.target == tg])
    b, c2, c0, r, n = res[tg]
    print(f"{tg}: n={n} chi2={c2:.1f} const={c0:.0f} best t0={b['t0']:.1f} tE={b['tE']:.0f} u0={b['u0']:.3f} fs={b['fs']:.2f} | "
          f"dchi2<4: t0 {r['t0'][0]:.1f}-{r['t0'][1]:.1f}, tE {r['tE'][0]:.0f}-{r['tE'][1]:.0f}, u0 {r['u0'][0]:.3f}-{r['u0'][1]:.2f}")

# figure: 12 candidates, flux relative to Oct 7 vs days since Oct 1, best single-lens model
col = {'F062': '#3b5bdb', 'F087': '#1c7ed6', 'F106': '#0ca678', 'F129': '#66a80f', 'F146': '#f59f00',
       'F158': '#f76707', 'F184': '#e03131', 'F213': '#862e9c'}
YL = {'cand2': (0.6, 3.0), 'cand3': (0.6, 2.4), 'cand5': (0.6, 1.6), 't5867': (0.6, 5.5), 't3825': (0, 12), 't6173': (0.3, 1.2), 't3006': (0, 2), 't5498': (0, 1.5), 't628': (0, 1.5), 'd2': (0.6, 3), 'd0': (0.6, 3), 'd1': (0.6, 3)}
fig, ax = plt.subplots(3, 4, figsize=(12.5, 8.4), sharey=False); ax = ax.ravel()
for a, tg, lab in zip(ax, ['cand2', 'cand3', 'cand5', 't5867', 't3825', 't6173', 't3006', 't5498', 't628', 'd2', 'd0', 'd1'], [f'Candidate {i}' for i in range(1, 13)]):
    S = P[P.target == tg]; b = res[tg][0]
    tt = np.linspace(61310, 61340, 400)
    t, y, w = b['w']; rs = np.random.default_rng(1)
    for q in b['ok'][rs.choice(len(b['ok']), min(40, len(b['ok'])), replace=False)]:
        m = mag(t, *q); c = ((y - m) * w).sum() / w.sum()
        a.plot(tt - MJD_OCT1, 10 ** (-0.4 * (mag(tt, *q) + c)), '-', color='0.75', lw=0.6, zorder=0)
    a.plot(tt - MJD_OCT1, 10 ** (-0.4 * (mag(tt, b['t0'], b['tE'], b['u0'], b['fs']) + b['c'])), 'k-', lw=1)
    for f, g in S.groupby('filt'):
        fl = 10 ** (-0.4 * g.dm); fe = fl * 0.4 * np.log(10) * g.e
        a.errorbar(g.t - MJD_OCT1, fl, fe, fmt='o', ms=4, color=col[f], label=f)
    a.set_title(lab, fontsize=10)
    if a in ax[8:]: a.set_xlabel('Days since 2026 Oct 1 (UT)')
    a.set_xlim(-3, 25); a.set_ylim(*YL[tg])
for a in (ax[0], ax[4], ax[8]): a.set_ylabel('Flux relative to Oct 7')
hl = {}
for a in ax:
    for hh, ll in zip(*a.get_legend_handles_labels()): hl.setdefault(ll, hh)
l = sorted(hl, key=lambda f: int(f[1:])); h = [hl[f] for f in l]
fig.legend(h, l, loc='upper center', ncol=8, fontsize=8, frameon=False, bbox_to_anchor=(0.5, 1.0))
fig.tight_layout(rect=(0, 0, 1, 0.97))
fig.savefig(f'{OUT}/fig1.pdf'); fig.savefig(f'{OUT}/fig1.png', dpi=200)
print('wrote', OUT)
