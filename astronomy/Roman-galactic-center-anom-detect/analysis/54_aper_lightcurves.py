# Oct 7 -> Oct 19 changes from catalog APERTURE fluxes (0.2" radius) instead of PSF fluxes.
# An aperture at the same sky position counts all light inside it on both dates, so the catalog's
# deblending choices (which companions it finds) cannot fake a change; the PSF core is unchanged
# between the dates within 0.2% (53_psf_vs_date.py). Same anchors, matching (0.1"), local
# correction and z as 19_lightcurves.py. Output: lc_aper_out/, lc/aper_census.parquet.
import os, sys, time, glob
import rpaths; exec(open(rpaths.src('19_lightcurves.py')).read().split("\nif __name__ ==")[0])
SL = f'{SCRATCH}/lc_cats_aper'; TO = f'{W}/lc_aper_out'
for d in (SL, TO): os.makedirs(d, exist_ok=True)
CA = ['ra', 'dec', 'psf_flux', 'psf_flux_err', 'psf_flags', 'aper02_flux', 'aper02_flux_err']

def slim(fset):
    p = f'{SL}/{fset}.parquet'
    if os.path.exists(p): return True
    import pyarrow.parquet as pq
    for k in range(4):
        try:
            with _fs().open(f'stpubdata/roman/public/1054/L4/{fset}_cat.parquet') as fh:
                T = pq.ParquetFile(fh).read(columns=CA).to_pandas()
            T = T[(T.psf_flux > 0) & (T.aper02_flux > 0) & np.isfinite(T.aper02_flux_err)]
            out = pd.DataFrame({'ra': T.ra.values, 'dec': T.dec.values,
                                'm': (ZP - 2.5 * np.log10(T.psf_flux.values)).astype('f4'),
                                'e': (1.0857 * T.aper02_flux_err.values / T.aper02_flux.values).astype('f4'),
                                'fl': T.psf_flags.values.astype('i4'),
                                'a': T.aper02_flux.values.astype('f4')})
            out.to_parquet(p + '.tmp', index=False); os.replace(p + '.tmp', p)
            return True
        except FileNotFoundError:
            return False
        except Exception as e:
            print('  retry', fset, type(e).__name__, str(e)[:60], flush=True); time.sleep(3 * (k + 1))
    return False

def anchor(i5, filt):
    a5, P5, PA5 = fp(5); a3, P3, PA3 = fp(3)
    fs5 = a5.fileSetName[i5]
    of = f'{TO}/{filt}_{i5:05d}.parquet'
    if os.path.exists(of): return 'done'
    A = load(fs5)
    if A is None: return 'nocat'
    path5 = PA5[i5]
    cand = [j for j in a3.index[a3.optical_element == filt] if PA3[j].intersects_path(path5)]
    ra0, dec0 = P5[i5][:, 0].mean(), P5[i5][:, 1].mean()
    xA, yA = tan(A.ra.values, A.dec.values, ra0, dec0)
    mA, eA, flA, aA = A.m.values.astype('f8'), A.e.values.astype('f8'), A.fl.values, A.a.values.astype('f8')
    xy = np.c_[xA, yA]
    in5 = full_inside(path5, A.ra.values, A.dec.values, 0.5)
    n, J = len(A), len(cand)
    D = np.full((n, J), np.nan); FL = flA.copy()
    for c, j in enumerate(cand):
        B = load(a3.fileSetName[j])
        if B is None: continue
        cov = in5 & full_inside(PA3[j], A.ra.values, A.dec.values, 0.5)
        if not cov.any(): continue
        xB, yB = tan(B.ra.values, B.dec.values, ra0, dec0)
        k = (xB > xA.min() - 3) & (xB < xA.max() + 3) & (yB > yA.min() - 3) & (yB < yA.max() + 3)
        if k.sum() < 50: continue
        tB = cKDTree(np.c_[xB[k], yB[k]]); aB = B.a.values[k].astype('f8'); flB = B.fl.values[k]
        dd, ii = tB.query(xy, distance_upper_bound=MATCH)
        hit = (dd < MATCH) & cov
        D[hit, c] = -2.5 * np.log10(aA[hit] / aB[ii[hit]])
        FL[hit] |= flB[ii[hit]]
        ok = hit & (flA == 0) & (mA > 13.5) & (mA < 20.5) & (eA < 0.05)
        D[:, c] -= local_corr(xA, yA, mA, D[:, c], ok)
    n3 = np.isfinite(D).sum(1)
    with np.errstate(all='ignore'):
        dm = np.nanmean(D, 1); sp = np.nanstd(D, 1)
    good = (n3 >= 2) & (flA == 0) & (eA < 0.1)
    sig = robust_sigma(mA, dm, good)
    pair = np.full(n, np.nan); two = n3 >= 2
    if two.any():
        o = np.argsort(~np.isfinite(D), axis=1, kind='stable')[:, :2]
        v = D[np.arange(n)[:, None], o]; pair[two] = (v[two, 0] - v[two, 1]) / np.sqrt(2)
    sig1 = robust_sigma(mA, pair, good)
    with np.errstate(all='ignore'):
        z = dm / sig; zs = sp * np.sqrt(n3 / np.maximum(n3 - 1, 1)) / sig1
    T = pd.DataFrame({'ra': A.ra.values, 'dec': A.dec.values, 'm5': mA.astype('f4'), 'e5': eA.astype('f4'),
                      'n3': n3.astype('i1'), 'fl': FL, 'dm': dm.astype('f4'), 'sig': sig.astype('f4'),
                      'z': z.astype('f4'), 'zs': zs.astype('f4')})
    T = T[T.n3 > 0]
    T.to_parquet(of + '.tmp', index=False); os.replace(of + '.tmp', of)
    return f'{len(T)} stars, {J} plan-3 exposures'

def census(zmin=5.0):
    """Significant changes (|z| >= zmin, >= 2 plan 3 exposures, unflagged, steady within the night)
    matched across filters at 0.1"; keep stars significant in >= 2 filters with the same sign."""
    S = {}
    for f in FILTS:
        rows = []
        for p in sorted(glob.glob(f'{TO}/{f}_*.parquet')):
            X = pd.read_parquet(p)
            rows.append(X[(X.n3 >= 2) & (X.fl == 0) & (X.e5 < 0.1) & (X.z.abs() >= zmin) & (X.zs < 3)])
        S[f] = pd.concat(rows).drop_duplicates(subset=['ra', 'dec'])
        print(f, len(S[f]), 'significant rows', flush=True)
    base = pd.concat([S[f].assign(src=f) for f in FILTS])
    xy = _xy(base.ra, base.dec); tr = cKDTree(xy)
    out = []
    for f in FILTS:
        X = S[f]; X = X.add_suffix('_' + f)
        X = X.rename(columns={f'ra_{f}': 'ra', f'dec_{f}': 'dec'}); out.append(X)
    # group by position: union of all significant rows within 0.1"
    pairs = tr.query_pairs(0.1, output_type='ndarray')
    import scipy.sparse as sp, scipy.sparse.csgraph as cg
    G = sp.coo_matrix((np.ones(len(pairs)), (pairs[:, 0], pairs[:, 1])), shape=(len(base), len(base)))
    _, lab = cg.connected_components(G, directed=False)
    base['grp'] = lab
    g = base.groupby('grp').agg(ra=('ra', 'mean'), dec=('dec', 'mean'), nf=('src', 'nunique'),
                                npos=('dm', lambda v: (v > 0).sum()), nneg=('dm', lambda v: (v < 0).sum()),
                                dm=('dm', 'median'), m5=('m5', 'median'))
    V = g[(g.nf >= 2) & ((g.npos == 0) | (g.nneg == 0))]
    V.to_parquet(f'{OUT}/aper_census.parquet')
    print('variables in >= 2 filters, same sign:', len(V), ' fades:', (V.dm > 0).sum(), ' brightenings:', (V.dm < 0).sum(), flush=True)
    return V

if __name__ == '__main__':
    t0 = time.time()
    slim_all((3, 5)); print('slim done', round(time.time() - t0), flush=True)
    run_all(procs=2)
    census()
