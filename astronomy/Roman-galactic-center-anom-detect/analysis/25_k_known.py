"""Known asteroids in dataset K (program 1083 plan 1, ecliptic field, 294 s exposures), with the same
method as pipeline/02_known_asteroids.py (module known_asteroids on the Nexus): SkyBoT at three epochs,
Roman-centric positions from JPL Horizons (-211), nearest L4 catalog source, control in an exposure
more than 0.5 h away. Writes asteroid_obs_planK.csv and mpc_obs_selected_K.csv (the MPC selection:
match < 0.3", catalog flags 0, no static source within 0.5" in the control, S/N > 5)."""
import numpy as np, pandas as pd
from astropy.time import Time
import known_asteroids as ka

ka.V_MAX = 24.0          # 294 s exposures reach fainter than the 60 s Galactic Center data
ka.CONE_DEG = 0.8        # the K field is about 0.9 x 0.6 deg


def k_footprints():
    a = pd.read_csv(f'{ka.WORK}/orion/obs_1083_all.csv')
    a = a[a.execution_plan == 1].reset_index(drop=True)
    a['t'] = Time(list(a.exposure_start_time.str[:23])).mjd + a.exposure_time / 2 / 86400   # mid-exposure
    polys = [np.array(s.split()[2:], float).reshape(-1, 2) for s in a.s_region]
    a['ra_c'] = [p[:, 0].mean() for p in polys]; a['dec_c'] = [p[:, 1].mean() for p in polys]
    return a, polys


def run():
    a, polys = k_footprints()
    pred = ka.predict(a, polys, 'K')
    res = ka.measure(a, polys, pred, 'K')
    res['snr'] = res.psf_flux / res.psf_flux_err
    res['t_mid'] = res.t
    sel = res[res.hit & (res.sep_as < 0.3) & (res['flags'].fillna(1) == 0) & (res.ctrl_min_as.fillna(9) > 0.5) & (res.snr > 5)]
    sel.to_csv(f'{ka.WORK}/mpc_obs_selected_K.csv', index=False)
    print(f'K: predicted {len(pred)} detections of {pred.name.nunique()} objects; hits {int(res.hit.sum())}; '
          f'selected for MPC {len(sel)} positions of {sel.name.nunique()} objects', flush=True)
    print(res.groupby('filt').hit.agg(['sum', 'size']).to_string())
    return res, sel
