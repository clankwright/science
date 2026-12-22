# Stage 2 of the light-curve work (after 19_lightcurves.combine()).
#   known_events(): recover 2026 OGLE/KMTNet microlensing events active in October inside the footprint;
#                   compare the measured Oct 7 -> Oct 19 change with the change their published fits predict.
#   select():       microlensing-like changes = significant in >= 2 filters, same sign, same size in every
#                   filter (achromatic), and steady within each night.
# Run on the Nexus in the kernel that ran combine() (needs T and C), or after reloading them.
import numpy as np, pandas as pd
from scipy.spatial import cKDTree

from rpaths import W
FILTS = ('F062', 'F184', 'F213')
DEC0 = np.radians(-29.0)


def xy(ra, dec):
    return np.c_[np.asarray(ra) * np.cos(DEC0) * 3600, np.asarray(dec) * 3600]


def known_events(C, ev_csv=f'{W}/lc/known_events_2026_footprint.csv'):
    """Rows of C seeded at known event positions, joined with the change their published fit predicts."""
    E = pd.read_csv(ev_csv)
    E['pred_dm'] = -2.5 * np.log10(E.A_p5 / E.A_p3)
    K = C[C.src.str.startswith('event:')].copy(); K['ev'] = K.src.str[6:]
    cols = ['ev'] + [f'{c}_{f}' for f in FILTS for c in ('m5', 'n3', 'dm', 'sig', 'z', 'zs', 'cons', 'sep')]
    out = E[['ev', 'ra', 'dec', 'b', 'I0', 'tE', 'u0', 'A_p3', 'A_p4', 'A_p5', 'pred_dm']].merge(K[cols], on='ev', how='inner')
    out['measured'] = out[[f'dm_{f}' for f in FILTS]].notna().any(axis=1)
    return out


def select(C, zmin=5.0, zs_max=3.0, tol=3.0, rel=0.25):
    """Microlensing-like: |z| >= zmin and consistent in >= 2 filters with the same sign, all measured
    filters agree within tol sigma (plus rel x |dm| for blending), plan 3 steady (zs < zs_max)."""
    out = []
    for r in C.itertuples(index=False):
        d = {f: (getattr(r, f'dm_{f}'), getattr(r, f'sig_{f}'), getattr(r, f'z_{f}'), getattr(r, f'zs_{f}'),
                 getattr(r, f'cons_{f}'), getattr(r, f'n3_{f}')) for f in FILTS}
        meas = {f: v for f, v in d.items() if np.isfinite(v[0]) and np.isfinite(v[1]) and v[5] >= 2}
        sig = {f: v for f, v in meas.items() if abs(v[2]) >= zmin and v[4] == 1}
        if len(sig) < 2: continue
        signs = {np.sign(v[0]) for v in sig.values()}
        if len(signs) != 1: continue
        if any(v[3] >= zs_max for v in meas.values() if np.isfinite(v[3])): continue
        fs = list(meas)
        ok = True
        for i in range(len(fs)):
            for j in range(i + 1, len(fs)):
                a, b = meas[fs[i]], meas[fs[j]]
                if abs(a[0] - b[0]) > tol * np.hypot(a[1], b[1]) + rel * max(abs(a[0]), abs(b[0])):
                    ok = False
        if not ok: continue
        out.append(r)
    S = pd.DataFrame(out)
    if len(S):
        S['dm_mean'] = S[[f'dm_{f}' for f in FILTS]].mean(axis=1)
        S['nf'] = S[[f'dm_{f}' for f in FILTS]].notna().sum(axis=1)
    return S


# ---- Oct 12 (plan 4, filters F106/F129/F158) check -------------------------------------------
# For each candidate, the total light within 0.5" is measured in every plan 3 and plan 4 catalog that
# covers it, for the candidate and ~all stars within 40". Neighbors (assumed steady) define a linear
# color relation m_p4 = a + b m_F184 + c m_F213 per plan 4 filter; the candidate's plan 4 excess over
# that prediction is its change from Oct 7 to Oct 12. Microlensing: the same excess in F106/F129/F158,
# between 0 and the Oct 19 change (or beyond it if the peak fell between).
P4F = ('F106', 'F129', 'F158')


def _region_mags(L, plan, filt, ra, dec, ref_ra, ref_dec, rad=45.0):
    a, P, PA = L.fp(plan)
    js = [j for j in a.index[a.optical_element == filt] if PA[j].contains_point((ra, dec))]
    out = []
    for j in js:
        B = L.load(a.fileSetName[j])
        if B is None: continue
        if not L.full_inside(PA[j], np.array([ra]), np.array([dec]), rad)[0]: continue
        x, y = L.tan(B.ra.values, B.dec.values, ra, dec)
        k = np.hypot(x, y) < rad + 2
        if k.sum() < 50: continue
        tr = cKDTree(np.c_[x[k], y[k]])
        rx, ry = L.tan(ref_ra, ref_dec, ra, dec)
        F = L.agg(tr, 10 ** (-0.4 * (B.m.values[k] - L.ZP)), np.c_[rx, ry], L.RAGG)
        with np.errstate(all='ignore'):
            out.append(L.ZP - 2.5 * np.log10(F))
    if not out: return None
    return np.nanmedian(np.vstack(out), 0)


def plan4_check(S, L, rad=40.0):
    """S: rows with ra, dec. L: namespace with the 19_lightcurves helpers. Returns S with d4_<filt>."""
    a3, P3, PA3 = L.fp(3)
    rows = []
    for r in S.itertuples(index=False):
        ra, dec = r.ra, r.dec
        js = [j for j in a3.index[a3.optical_element == 'F213'] if PA3[j].contains_point((ra, dec))]
        if not js: rows.append({}); continue
        B = L.load(a3.fileSetName[js[0]])
        x, y = L.tan(B.ra.values, B.dec.values, ra, dec)
        k = (np.hypot(x, y) < rad) & (B.e.values < 0.03) & (B.fl.values == 0) & (np.hypot(x, y) > 0.6)
        ref_ra = np.r_[ra, B.ra.values[k]]; ref_dec = np.r_[dec, B.dec.values[k]]
        M = {}
        for plan, f in [(3, 'F184'), (3, 'F213'), (4, 'F106'), (4, 'F129'), (4, 'F158')]:
            M[f] = _region_mags(L, plan, f, ra, dec, ref_ra, ref_dec)
        out = {}
        if M['F184'] is None or M['F213'] is None: rows.append(out); continue
        for g in P4F:
            if M[g] is None: continue
            y4 = M[g]; X = np.c_[np.ones(len(y4)), M['F184'], M['F213']]
            ok = np.isfinite(y4) & np.isfinite(X).all(1); ok[0] = False
            ok &= (M['F213'] > 13.5)
            if ok.sum() < 30: continue
            for _ in range(4):
                c, *_ = np.linalg.lstsq(X[ok], y4[ok], rcond=None)
                res = y4 - X @ c
                s = 1.4826 * np.nanmedian(np.abs(res[ok]))
                ok &= np.abs(res) < 4 * s
            near = ok & (np.abs(M['F213'] - M['F213'][0]) < 1.0)
            sl = 1.4826 * np.nanmedian(np.abs(res[near])) if near.sum() > 10 else s
            out[f'd4_{g}'] = res[0]; out[f's4_{g}'] = sl; out[f'n4_{g}'] = int(ok.sum())
        rows.append(out)
    R = pd.DataFrame(rows, index=S.index)
    return pd.concat([S, R], axis=1)


# ---- final cuts of the first search (F062 required) -------------------------------------------
def tight(S):
    """All three filters, equal change (chi2 < 6, 3% allowance), steady on Oct 7 (zs < 2), |change| >= 0.1 mag."""
    D = S[[f'dm_{f}' for f in FILTS]].values.astype(float); E = S[[f'sig_{f}' for f in FILTS]].values.astype(float); w = 1 / E ** 2
    mu = (D * w).sum(1) / w.sum(1); chi2 = ((D - mu[:, None]) ** 2 / (E ** 2 + (0.03 * mu[:, None]) ** 2)).sum(1)
    S = S.assign(mu=mu, chi2=chi2)
    zs = S[[f'zs_{f}' for f in FILTS]].max(axis=1, skipna=False)
    return S[np.isfinite(D).all(1) & (chi2 < 6) & (zs < 2) & (abs(mu) >= 0.1)].sort_values('mu')


def gold(S):
    """|change| >= 0.2 mag and an Oct 12 F158 change above 2 sigma lying between 0 and the Oct 19 change (25% allowance)."""
    f = S.d4_F158 / S.mu
    return S[(abs(S.mu) >= 0.2) & (abs(S.d4_F158) > 2 * S.s4_F158) & (f > 0) & (f < 1.25)]


if __name__ == '__main__':
    from rpaths import load
    L = load('19_lightcurves.py'); C = pd.read_parquet(f'{W}/lc/lc_flagged.parquet')
    S = select(C); T = plan4_check(tight(S).reset_index(drop=True), L); G = gold(T)
    T.to_csv(f'{W}/lc/ml_candidates.csv', index=False); G.to_csv(f'{W}/lc/ml_gold.csv', index=False)
    print(f'microlensing-like {len(S)}, tight {len(T)}, gold {len(G)}')
