# Cutout grid for tracklets: each row shows exposure A and B centered on the midpoint,
# green circle = position in A, red = position in B. Prints the PNG as base64.
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt, io, base64, numpy as np
from astropy.visualization import ZScaleInterval


def grid(T, ids, H=30):
    fig, ax = plt.subplots(len(ids), 2, figsize=(5, 2.5 * len(ids)), squeeze=False)
    for row, k in enumerate(ids):
        r = T.loc[k]
        for col, fs in enumerate((r.f1, r.f2)):
            dm = tk.calimg(fs); w = dm.meta.wcs
            x1, y1 = [float(v) for v in w.invert(r.ra1, r.dec1)]; x2, y2 = [float(v) for v in w.invert(r.ra2, r.dec2)]
            xc, yc = int(round((x1 + x2) / 2)), int(round((y1 + y2) / 2))
            cut = np.asarray(dm.data[yc - H:yc + H, xc - H:xc + H], dtype=float)
            lo, hi = ZScaleInterval().get_limits(cut)
            ax[row, col].imshow(cut, origin='lower', cmap='gray', vmin=lo, vmax=hi)
            ax[row, col].plot([x1 - xc + H], [y1 - yc + H], 'o', mfc='none', mec='lime', ms=9)
            ax[row, col].plot([x2 - xc + H], [y2 - yc + H], 'o', mfc='none', mec='red', ms=9)
            ax[row, col].set_xticks([]); ax[row, col].set_yticks([])
            lab = r.known if isinstance(r.known, str) and r.known else 'unknown'
            ax[row, col].set_title(f"#{k} {lab} m={r.mag1:.1f} v={r.rate:.2f}\"/min {'A' if col == 0 else 'B'}", fontsize=7)
    plt.tight_layout(); b = io.BytesIO(); plt.savefig(b, format='png', dpi=110); plt.close(fig)
    print('B64START' + base64.b64encode(b.getvalue()).decode() + 'B64END')
