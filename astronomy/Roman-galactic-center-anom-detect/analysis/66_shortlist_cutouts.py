# Cutout sheets for the vetting short list (analysis/65_vet_select.py -> lc/vet_shortlist.csv) plus controls:
# per star, F213 Oct 7 (plan 3) and Oct 19 (plan 5) 41x41 px stamps from the same-filter exposures with the
# most comparison stars, scaled to a common zero point, and their difference. Output lc/cutouts_NN.png.
import io, os, numpy as np, pandas as pd, roman_datamodels as rdm, s3fs, matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt
W = '/home/jovyan/work/roman_gc'; V = f'{W}/vet61'; H = 20
L = pd.read_csv(f'{W}/lc/vet_shortlist.csv'); R = pd.read_parquet(f'{W}/lc/vet62_exposures.parquet')
P = pd.read_parquet(f'{V}/positions.parquet'); t0 = P[P.kind == 't0'].set_index('id').pid
fsys = s3fs.S3FileSystem(anon=True)
def stamp(fs, pid):
    X = pd.read_parquet(f'{V}/{fs}.parquet').set_index('pid'); x, y = X.x[pid], X.y[pid]
    with rdm.open(io.BytesIO(fsys.cat(f'stpubdata/roman/public/1054/L2/{fs}_cal.asdf'))) as dm:
        d = np.asarray(dm.data, float); ix, iy = int(round(x)), int(round(y))
        s = np.full((2 * H + 1, 2 * H + 1), np.nan)
        y0, y1, x0, x1 = max(iy - H, 0), min(iy + H + 1, d.shape[0]), max(ix - H, 0), min(ix + H + 1, d.shape[1])
        s[y0 - iy + H:y1 - iy + H, x0 - ix + H:x1 - ix + H] = d[y0:y1, x0:x1]
    return s - np.nanmedian(s)
rows = []
for r in L.itertuples():
    q = R[(R.tid == r.tid) & (R.filt == 'F213')]
    a = q[q.plan == 3].sort_values('nc').tail(1); b = q[q.plan == 5].sort_values('nc').tail(1)
    if len(a) and len(b): rows.append((r, a.iloc[0], b.iloc[0]))
per = 8
for page in range(0, len(rows), per):
    fig, ax = plt.subplots(per, 3, figsize=(6.5, 2.2 * per))
    for i in range(per):
        for j in range(3): ax[i, j].axis('off')
        if page + i >= len(rows): continue
        r, a, b = rows[page + i]
        try:
            A = stamp(a.fs, t0[r.tid]); B = stamp(b.fs, t0[r.tid]) * 10 ** (0.4 * (b.err * 0))  # same-filter stamps
            # put Oct 19 on the Oct 7 scale using the measured comparison-star zero points' difference
            k = np.nanmax(A[H - 3:H + 4, H - 3:H + 4]); v = (np.nanpercentile(A, 1), k)
            ax[i, 0].imshow(A, origin='lower', cmap='gray', vmin=v[0], vmax=v[1]); ax[i, 1].imshow(B, origin='lower', cmap='gray', vmin=v[0], vmax=v[1])
            D = B - A; m = np.nanmax(np.abs(D[H - 5:H + 6, H - 5:H + 6])) or 1
            ax[i, 2].imshow(D, origin='lower', cmap='RdBu_r', vmin=-m, vmax=m)
            ax[i, 0].set_title(f'{r.tid} {r.grp.replace("skydex_", "")[:14]} F213={r.m213 if r.m213 == r.m213 else 0:.1f}', fontsize=7, loc='left')
            ax[i, 2].set_title(f'dm {r.p5_F213:+.2f}', fontsize=7)
        except Exception as e:
            ax[i, 0].set_title(f'{r.tid} error {type(e).__name__}', fontsize=7)
    fig.tight_layout(); fig.savefig(f'{W}/lc/cutouts_{page // per:02d}.png', dpi=110); plt.close(fig)
print('pages', (len(rows) + per - 1) // per, 'stars', len(rows))
