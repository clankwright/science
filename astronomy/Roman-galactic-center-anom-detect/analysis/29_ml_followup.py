"""Follow-up checks for microlensing candidates 2, 3, 5 (run locally, 2026-12-13).

1. Nearest 2026 OGLE EWS and KMTNet alert events to each candidate.
2. Known objects / variables: SIMBAD (Harvard mirror) and VizieR (CfA mirror) cone searches.
   CDS Strasbourg returned 404 for SIMBAD TAP and VizieR on 2026-12-11 and 2026-12-13.
3. Later Roman coverage: MAST Roman mission search within 1".

Usage: .venv/bin/python analysis/29_ml_followup.py OUTDIR
"""
import html, math, os, re, sys
import requests

CANDS = {'cand2': (265.60401, -28.25924), 'cand3': (267.65977, -30.27733), 'cand5': (268.68558, -29.54384)}
OGLE = 'https://www.astrouw.edu.pl/ogle/ogle4/ews/2026/lenses.par'
KMT = 'https://kmtnet.kasi.re.kr/ulens/event/2026/'
SIMBAD_TAP = 'https://simbad.harvard.edu/simbad/sim-tap/sync'
VIZIER = 'https://vizier.cfa.harvard.edu/viz-bin/asu-tsv'
VIZ_CATS = ['B/vsx/vsx', 'I/358/varisum', 'II/246/out']   # VSX (includes OGLE variables), Gaia DR3 variability, 2MASS


def sexa(ra, de):
    h, m, s = map(float, ra.split(':'))
    sg = -1 if de.strip().startswith('-') else 1
    d, dm, ds = (abs(float(x)) for x in de.split(':'))
    return 15 * (h + m / 60 + s / 3600), sg * (d + dm / 60 + ds / 3600)


def events():
    ev = []
    for line in requests.get(OGLE, timeout=60).text.splitlines()[2:]:
        p = line.split()
        if len(p) >= 10:
            ra, de = sexa(p[3], p[4]); ev.append(('OGLE-' + p[0], ra, de, p[5], p[7]))
    s = requests.get(KMT, timeout=120).text
    for r in re.findall(r'<tr.*?</tr>', s, re.S)[1:]:
        c = [html.unescape(re.sub('<[^>]*>', '', x)).strip() for x in re.findall(r'<t[dh].*?</t[dh]>', r, re.S)]
        ra, de = sexa(c[4], c[5]); ev.append((c[0], ra, de, c[6], c[7]))
    return ev


def sep(ra1, de1, ra2, de2):
    return math.hypot((ra1 - ra2) * math.cos(math.radians(de1)), de1 - de2) * 3600


def main(out):
    os.makedirs(out, exist_ok=True)
    ev = events()
    print(f'events: {sum(e[0].startswith("OGLE") for e in ev)} OGLE, {sum(e[0].startswith("KMT") for e in ev)} KMTNet')
    for k, (ra, de) in CANDS.items():
        near = sorted((sep(ra, de, e[1], e[2]), e) for e in ev)[:3]
        print(k, 'nearest events:', [(round(d), e[0]) for d, e in near])
        q = (f"SELECT main_id, otype FROM basic WHERE CONTAINS(POINT('ICRS',ra,dec),"
             f"CIRCLE('ICRS',{ra},{de},0.0015))=1")
        t = requests.get(SIMBAD_TAP, params={'request': 'doQuery', 'lang': 'adql', 'format': 'tsv', 'query': q}, timeout=60).text
        print(k, 'SIMBAD within 5.4":', len(t.strip().splitlines()) - 1)
        for cat in VIZ_CATS:
            t = requests.get(VIZIER, params={'-source': cat, '-c': f'{ra} {de}', '-c.rs': 2, '-out.add': '_r'}, timeout=120).text
            n = sum(1 for l in t.splitlines() if l and not l.startswith('#') and re.match(r'^\s*\d', l))
            print(k, cat, 'rows within 2":', n)
    try:
        from astroquery.mast import MastMissions
        import astropy.units as u
        m = MastMissions(mission='roman')
        for k, (ra, de) in CANDS.items():
            df = m.query_region(f'{ra} {de}', radius=1 * u.arcsec, limit=5000,
                                select_cols=['program', 'execution_plan', 'optical_element', 'exposure_start_time']).to_pandas()
            df['d'] = df.exposure_start_time.astype(str).str[:10]
            df.to_csv(f'{out}/{k}_roman_coverage.csv', index=False)
            print(k, 'Roman products:', len(df), 'last date', df.d.max())
    except ImportError:
        print('astroquery not installed: skipped MAST')


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else 'out/lc/followup')
