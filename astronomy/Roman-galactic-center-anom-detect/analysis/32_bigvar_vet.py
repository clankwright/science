"""Image-level vetting of the large variables (change >= 1 mag, same sign, in both F184 and F213
between Oct 7 and Oct 19). Runs standalone on the Nexus:
    python -u 32_bigvar_vet.py > bigvar_vet.log 2>&1
Uses the forced-photometry vetting of analysis/22_ml_vet.py (_22.py on the Nexus): every plan 3-5
exposure covering the target, aperture photometry at the fixed sky position, zero point from
nearby comparison stars. Also saves 41x41 px stamps (first plan 3 and first plan 5 F213 exposure)
for a by-eye check. Targets: the 189 in lc/bigvar_ir.parquet with plan 5 F213 < 20 mag;
with argument 'faint', the rest (F213 >= 20), photometry only.
Output: lc/bigvar_vet_phot.csv, lc/bigvar_stamps.npz.
"""
import sys, os, io, types, time
import numpy as np, pandas as pd
from scipy.spatial import cKDTree

W = '/home/jovyan/work/roman_gc'
sys.path.insert(0, W)
L = types.ModuleType('L'); exec(open(f'{W}/_19.py').read(), L.__dict__)
exec(open(f'{W}/_22.py').read())          # phot, exposures, comps, measure_one, vet
import roman_datamodels as rdm

OUT = f'{W}/lc/bigvar_vet_phot.csv'
ST = f'{W}/lc/bigvar_stamps.npz'
H = 20


def stamp(fs, ra, dec):
    with rdm.open(io.BytesIO(L._fs().cat(f'stpubdata/roman/public/1054/L2/{fs}_cal.asdf'))) as dm:
        x, y = dm.meta.wcs.invert(ra, dec)
        ix, iy = int(round(float(x))), int(round(float(y)))
        d = np.asarray(dm.data)
        if ix - H < 0 or iy - H < 0 or ix + H >= d.shape[1] or iy + H >= d.shape[0]: return None
        return np.array(d[iy - H:iy + H + 1, ix - H:ix + H + 1], 'f4')


def main():
    T = pd.read_parquet(f'{W}/lc/bigvar_ir.parquet')
    faint = len(sys.argv) > 1 and sys.argv[1] == 'faint'      # the 157 with F213 >= 20, no stamps
    T = (T[T.m5_F213 >= 20] if faint else T[T.m5_F213 < 20]).sort_values('m5_F213')
    print(len(T), 'targets', flush=True)
    done = set(pd.read_csv(OUT).target) if os.path.exists(OUT) else set()
    stamps = dict(np.load(ST)) if os.path.exists(ST) else {}
    for i, r in T.iterrows():
        name = f'v{i}'
        if name in done: continue
        t0 = time.time()
        try:
            R = vet(name, r.ra, r.dec)
        except Exception as e:
            print(name, 'ERR', type(e).__name__, str(e)[:100], flush=True); continue
        R['ra'], R['dec'] = r.ra, r.dec
        R.to_csv(OUT, mode='a', header=not os.path.exists(OUT), index=False)
        for p in (() if faint else (3, 5)):
            k = R[(R.plan == p) & (R.filt == 'F213')]
            if len(k):
                try:
                    s = stamp(k.fs.iloc[0], r.ra, r.dec)
                    if s is not None: stamps[f'{name}_p{p}'] = s
                except Exception as e:
                    print(name, 'stamp ERR', str(e)[:80], flush=True)
        if not faint: np.savez(ST + '.tmp.npz', **stamps); os.replace(ST + '.tmp.npz', ST)
        print(name, f'{time.time() - t0:.0f}s', flush=True)
    print('ALL DONE', flush=True)


if __name__ == '__main__':
    main()
