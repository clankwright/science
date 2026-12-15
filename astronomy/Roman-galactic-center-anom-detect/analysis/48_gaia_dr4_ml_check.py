"""Gaia DR4 check of microlensing candidates 2, 3, 5 (run locally, 2026-12-14).

For the research note's claim that the candidates were quiet before 2020.
1. DR4 gaia_source and crowded_field_source within 1.5" of each candidate (ESA Gaia TAP, async).
2. For each match: phot_variable_flag, vari_summary G statistics, vari_classifier_result, vari_microlensing,
   science_alerts (Gaia alerts) membership.
3. Epoch photometry from the Gaia DataLink service (RETRIEVAL_TYPE=EPOCH_PHOTOMETRY, DATAMODEL_STANDARD;
   the old INDIVIDUAL structure is deprecated and returns 500). DR3 has no epoch photometry for these sources.
4. Candidate 2 against DR4 neighbors within 3' and G within 0.5 mag: fraction flagged VARIABLE and the
   percentile of its vari_summary scatter.
5. Largest brightening in the epoch light curve: single points and 30-day bins vs the median.

Output: out/gaia_ml/dr4_cands.txt (log), out/gaia_ml/dr4_epoch_<cand>.csv, out/gaia_ml/dr4_epoch.png.
Usage: .venv/bin/python analysis/48_gaia_dr4_ml_check.py
"""
import io, os, time
import numpy as np, pandas as pd, requests

CANDS = {'cand2': (265.60401, -28.25924), 'cand3': (267.65977, -30.27733), 'cand5': (268.68558, -29.54384)}
TAP = 'https://gea.esac.esa.int/tap-server/tap/async'
DL = 'https://gea.esac.esa.int/data-server/data'
OUT = 'out/gaia_ml'; os.makedirs(OUT, exist_ok=True)
GAIA_T0 = 2455197.5          # Gaia time = BJD - 2455197.5 (TCB)
log = open(f'{OUT}/dr4_cands.txt', 'w')


def say(*a):
    s = ' '.join(str(x) for x in a); print(s, flush=True); log.write(s + '\n')


def tap(q, tries=3):
    for k in range(tries):
        r = requests.post(TAP, data={'REQUEST': 'doQuery', 'LANG': 'ADQL', 'FORMAT': 'csv', 'PHASE': 'RUN', 'QUERY': q},
                          timeout=300, allow_redirects=False)
        job = r.headers['Location']
        for _ in range(180):
            ph = requests.get(job + '/phase', timeout=60).text
            if ph in ('COMPLETED', 'ERROR', 'ABORTED'): break
            time.sleep(5)
        if ph == 'COMPLETED':
            return pd.read_csv(io.StringIO(requests.get(job + '/results/result', timeout=300).text))
        say('  TAP', ph, 'retry', k + 1)
    raise RuntimeError(q)


def epochs(sid):
    r = requests.get(DL, params={'RETRIEVAL_TYPE': 'EPOCH_PHOTOMETRY', 'ID': sid, 'DATA_STRUCTURE': 'DATAMODEL_STANDARD',
                                 'FORMAT': 'csv', 'RELEASE': 'Gaia DR4', 'VALID_DATA': 'false'}, timeout=600)
    r.raise_for_status()
    return pd.read_csv(io.StringIO(r.text)) if r.text.strip() else pd.DataFrame()


def jd2date(t):
    return pd.to_datetime(t + GAIA_T0 - 2440587.5, unit='D').strftime('%Y-%m-%d')


lcs = {}
for k, (ra, de) in CANDS.items():
    cone = f"CONTAINS(POINT(ra,dec),CIRCLE({ra},{de},{1.5 / 3600}))=1"
    g = tap(f"SELECT source_id, ra, dec, phot_g_mean_mag, bp_rp, phot_g_n_obs, phot_variable_flag, phot_variable_score "
            f"FROM gaiadr4.gaia_source WHERE {cone}")
    c = tap(f"SELECT source_id, region_name, ra, dec, phot_g_mean_mag, phot_g_n_obs, has_epoch_photometry, "
            f"phot_g_flux_min, phot_g_flux_median, phot_g_flux_max, phot_g_flux_mad FROM gaiadr4.crowded_field_source WHERE {cone}")
    for t in (g, c):
        t['sep'] = np.hypot((t.ra - ra) * np.cos(np.radians(de)), t.dec - de) * 3600
    say(f'== {k} {ra} {de}')
    say(' gaia_source within 1.5":\n' + (g.sort_values('sep').to_string(index=False) if len(g) else '  none'))
    say(' crowded_field_source within 1.5":\n' + (c.sort_values('sep').to_string(index=False) if len(c) else '  none'))
    for sid in g[g.sep < 0.5].source_id:
        for tab in ('vari_summary', 'vari_classifier_result', 'vari_microlensing', 'science_alerts'):
            cols = ('source_id, num_selected_g_fov, time_duration_g_fov, min_mag_g_fov, median_mag_g_fov, max_mag_g_fov, '
                    'std_dev_mag_g_fov, mad_mag_g_fov, std_dev_over_rms_err_mag_g_fov, abbe_mag_g_fov'
                    if tab == 'vari_summary' else '*')
            t = tap(f'SELECT {cols} FROM gaiadr4.{tab} WHERE source_id={sid}')
            if tab == 'vari_classifier_result' and len(t):
                p = t.filter(like='prob_').iloc[0].sort_values(ascending=False)
                say(f' {tab}: best class {t.classifier_best_class_name.iloc[0]}; top probs',
                    ', '.join(f'{a[5:]} {b:.2f}' for a, b in p.head(3).items()), f'; microlensing {p["prob_microlensing"]:.1e}')
            else:
                say(f' {tab}:', 'none' if not len(t) else '\n' + t.to_string(index=False))
        e = epochs(sid)
        say(f' DR4 epoch photometry rows: {len(e)}')
        if len(e):
            e.to_csv(f'{OUT}/dr4_epoch_{k}.csv', index=False)
            G = e[e.g_mag.notna()].sort_values('g_obs_time')
            med = G.g_mag.median(); mad = 1.4826 * (G.g_mag - med).abs().median()
            say(f'  G points {len(G)}, {jd2date(G.g_obs_time.min())} to {jd2date(G.g_obs_time.max())}; '
                f'median {med:.3f}, robust sd {mad:.3f}, brightest {G.g_mag.min():.3f} ({med - G.g_mag.min():.2f} above median), '
                f'faintest {G.g_mag.max():.3f}')
            say('  points >= 0.2 mag brighter than median:', int((G.g_mag < med - 0.2).sum()),
                '; >= 0.1 mag:', int((G.g_mag < med - 0.1).sum()))
            G['bin'] = (G.g_obs_time // 30).astype(int)
            B = G.groupby('bin').agg(t=('g_obs_time', 'mean'), m=('g_mag', 'median'), n=('g_mag', 'size'))
            B = B[B.n >= 3]
            v = np.split(G.g_obs_time.values, np.where(np.diff(G.g_obs_time.values) > 2)[0] + 1)
            gaps = np.diff([x.mean() for x in v])
            say(f'  visits (points within 2 d grouped): {len(v)}; median gap {np.median(gaps) if len(gaps) else 0:.0f} d, '
                f'largest gap {gaps.max() if len(gaps) else 0:.0f} d; gaps > 60 d: {int((gaps > 60).sum())}')
            if len(B): say(f'  30-day bins with >= 3 points: {len(B)}; brightest bin {med - B.m.min():.3f} mag above median '
                f'({jd2date(B.t[B.m.idxmin()])}); bin medians range {B.m.min():.3f}-{B.m.max():.3f}')
            lcs[k] = (G, med)

# candidate 2 against its neighbors
ra, de = CANDS['cand2']
n = tap(f"SELECT g.source_id, g.phot_variable_flag, v.std_dev_mag_g_fov, v.mad_mag_g_fov, v.std_dev_over_rms_err_mag_g_fov, "
        f"v.min_mag_g_fov, v.median_mag_g_fov FROM gaiadr4.gaia_source AS g LEFT OUTER JOIN gaiadr4.vari_summary AS v "
        f"ON g.source_id=v.source_id WHERE CONTAINS(POINT(g.ra,g.dec),CIRCLE({ra},{de},0.05))=1 "
        f"AND g.phot_g_mean_mag BETWEEN 19.56 AND 20.56")
me = n[n.source_id == 4060582310662534784].iloc[0]
v = n[n.std_dev_mag_g_fov.notna() & (n.source_id != me.source_id)]
say(f'== cand2 neighbors (3', G 19.56-20.56): {len(n)}; flags', n.phot_variable_flag.value_counts().to_dict())
say(f'  with vari_summary: {len(v)}')
for col in ('std_dev_mag_g_fov', 'mad_mag_g_fov', 'std_dev_over_rms_err_mag_g_fov'):
    say(f'  {col}: cand2 {me[col]:.3f}, percentile {100 * (v[col] < me[col]).mean():.0f}, neighbor median {v[col].median():.3f}')
br = v.median_mag_g_fov - v.min_mag_g_fov
say(f'  brightest-point excess: cand2 {me.median_mag_g_fov - me.min_mag_g_fov:.3f}, percentile '
    f'{100 * (br < me.median_mag_g_fov - me.min_mag_g_fov).mean():.0f}, neighbor median {br.median():.3f}')

if lcs:
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
    fig, ax = plt.subplots(len(lcs), 1, figsize=(8, 2.6 * len(lcs)), squeeze=False)
    for a, (k, (G, med)) in zip(ax[:, 0], lcs.items()):
        yr = 2010 + (G.g_obs_time + GAIA_T0 - 2455197.5) / 365.25   # Gaia time 0 = 2010.0
        a.plot(yr, G.g_mag, '.', ms=4); a.axhline(med, color='k', lw=0.6)
        a.invert_yaxis(); a.set_ylabel('G (mag)'); a.set_title(f'{k}: Gaia DR4 epoch photometry', fontsize=9)
    ax[-1, 0].set_xlabel('Year'); fig.tight_layout(); fig.savefig(f'{OUT}/dr4_epoch.png', dpi=150)
say('done')
