"""Rotation-corrected colors of the bright dataset K Kuiper belt candidates.

The filters were observed in sequence (F146 16:20-18:19, F106 20:13-00:16, F158 02:04-06:07 UTC,
Sep 30 - Oct 1 2026), so a rotating object's brightness change between blocks leaks into its
colors. Model per object: m(t, filter) = m_filter + LC(t), with LC a 2-harmonic Fourier series
(double-peaked light curve) of period P, shared by all filters. For each P on a grid (1.5-48 h)
the model is linear and is solved by weighted least squares on the per-frame aperture magnitudes
(out/kcolors/lc.csv from analysis/27_k_colors.py). Errors are scaled so the best model has reduced
chi2 = 1. Accepted periods: delta chi2 < 9.21 (2 extra parameters' 99% level is not right for a
period scan, so this is a pragmatic cut) from the best; the constant-brightness model (LC = 0)
is compared with the best variable model by the Bayesian information criterion (BIC).

Reported colors are the model's rotation-averaged m_F106 - m_F158 and m_F106 - m_F146 relative
to the Sun (solar F106-F158 = -0.141, F106-F146 = -0.109), at the best period, with the full range
over accepted periods as the systematic error.

Output: out/kbo2/rotcolors.csv.  Usage: .venv/bin/python analysis/49_kbo_rotcolors.py
"""
import numpy as np, pandas as pd

SUN = {'F158': -0.141, 'F146': -0.109}
IDS = ['K05', 'K40', 'K04', 'K03', 'K01', 'K39', 'K02', 'K31', 'K26', 'K30', 'K33', 'K32', 'K28']
FILT = ['F106', 'F158', 'F146']


def design(t, f, P, nh=2):
    X = [(f == k).astype(float) for k in FILT]
    if P is not None:
        for h in range(1, nh + 1):
            X += [np.cos(2 * np.pi * h * t / P), np.sin(2 * np.pi * h * t / P)]
    return np.array(X).T


def solve(t, f, m, w, P):
    X = design(t, f, P); A = X * w[:, None]; b = m * w
    beta, *_ = np.linalg.lstsq(A, b, rcond=None)
    chi = ((A @ beta - b) ** 2).sum()
    cov = np.linalg.pinv(A.T @ A)
    return beta, chi, cov, X.shape[1]


def main():
    L = pd.read_csv('out/kcolors/lc.csv'); C = pd.read_csv('out/orion/k_kbo_candidates.csv').set_index('id')
    rows = []
    for oid in IDS:
        d = L[(L.id == oid) & (L.flux_njy > 0) & np.isfinite(L.err_njy)].copy()
        d = d[d.filt.isin(FILT)]
        present = [k for k in FILT if (d.filt == k).sum() >= 5]
        d = d[d.filt.isin(present)]
        t = (d.t_mjd.values - d.t_mjd.min()) * 24
        m = -2.5 * np.log10(d.flux_njy.values * 1e-9 / 3631); e = 1.0857 * d.err_njy.values / d.flux_njy.values
        # 4-sigma clip about a per-filter running median (cosmic rays, masked pixels)
        keep = np.ones(len(d), bool)
        for k in present:
            s = d.filt.values == k; r = m[s] - pd.Series(m[s]).rolling(7, center=True, min_periods=3).median().values
            keep[np.where(s)[0][np.abs(r) > 4 * 1.4826 * np.nanmedian(np.abs(r))]] = False
        t, m, e, f = t[keep], m[keep], e[keep], d.filt.values[keep]
        w = 1 / e
        b0, chi0, cov0, k0 = solve(t, f, m, w, None)
        Ps = np.exp(np.linspace(np.log(1.5), np.log(48), 600))
        res = [solve(t, f, m, w, P) for P in Ps]
        chis = np.array([r[1] for r in res]); j = int(np.argmin(chis))
        n = len(m); scale = chis[j] / (n - res[j][3])             # error rescaling (reduced chi2 of the best model)
        bic_var = chis[j] / scale + res[j][3] * np.log(n); bic_c = chi0 / scale + k0 * np.log(n)
        ok = np.where((chis - chis[j]) / scale < 9.21)[0]

        def colors(beta, cov):
            out = {}
            for k in ('F158', 'F146'):
                if k in present:
                    i0, i1 = FILT.index('F106'), FILT.index(k)
                    # indices in the design: FILT order, all three columns always present (zero columns if absent)
                    out[k] = (beta[i0] - beta[i1] - SUN[k], np.sqrt((cov[i0, i0] + cov[i1, i1] - 2 * cov[i0, i1]) * scale))
            return out
        cb = colors(res[j][0], res[j][2]); c0 = colors(b0, cov0)
        row = dict(id=oid, F106=C.F106_phot[oid], n=n, best_P_h=Ps[j], amp_mag=2 * np.hypot(*res[j][0][3:5]) if len(res[j][0]) > 4 else 0,
                   err_scale=np.sqrt(scale), dBIC_const_minus_var=bic_c - bic_var,
                   P_accepted_h=f'{Ps[ok].min():.1f}-{Ps[ok].max():.1f}' if len(ok) else '')
        for k in ('F158', 'F146'):
            if k in cb:
                vals = [colors(res[i][0], res[i][2])[k][0] for i in ok]
                row[f'F106_{k}_sun_const'] = c0[k][0]; row[f'F106_{k}_sun_rot'] = cb[k][0]; row[f'e_{k}_stat'] = cb[k][1]
                row[f'{k}_rot_min'] = min(vals); row[f'{k}_rot_max'] = max(vals)
        rows.append(row)
    O = pd.DataFrame(rows); O.to_csv('out/kbo2/rotcolors.csv', index=False)
    with pd.option_context('display.width', 250):
        print(O.round(3).to_string(index=False))


if __name__ == '__main__':
    main()
