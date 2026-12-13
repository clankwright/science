"""Build an ADES report (PSV and XML) of Roman (MPC code 289) asteroid positions. Runs on the Nexus
(needs astroquery for JPL Horizons, and lxml to validate against the ADES submit.xsd).

Usage (in the Nexus kernel): exec this file, then
    build(['mpc_obs_selected.csv', 'mpc_obs_selected_K.csv'], 'roman_known_asteroids', programs='1054, 1083')
Input CSV columns: name, number, t_mid (MJD UTC, mid-exposure), ra_obs, dec_obs, snr, filt.
Optional: trksub (unidentified object: observer's tracklet id, no name/number), rms (arcsec, overrides
the S/N formula), notes (ADES note codes, e.g. K for a stacked-image position).
"""
import numpy as np, pandas as pd
from astropy.time import Time
from astroquery.jplhorizons import Horizons

AU_KM = 149597870.7
W = '/home/jovyan/work/roman_gc'


def roman_geocentric(mjd_utc):
    """Roman's geocentric ICRF position (km) at each UTC MJD (Horizons epochs are TDB)."""
    jd_tdb = Time(mjd_utc, format='mjd', scale='utc').tdb.jd
    u, inv = np.unique(jd_tdb, return_inverse=True)          # Horizons returns epochs sorted: query sorted
    pos = np.zeros((len(u), 3))
    for k in range(0, len(u), 50):
        e = Horizons(id='-211', location='500@399', epochs=list(u[k:k + 50])).vectors(refplane='earth')
        assert np.allclose(np.asarray(e['datetime_jd'], float), u[k:k + 50], atol=1e-6)
        pos[k:k + 50] = np.column_stack([np.asarray(e[c], float) for c in ('x', 'y', 'z')]) * AU_KM
    return pos[inv]


HEADER = """# version=2022
# observatory
! mpcCode 289
# submitter
! name [SUBMITTER NAME, POSTAL ADDRESS]
# measurers
! name [MEASURER NAME]
# observers
! name [OBSERVERS]
# telescope
! name Nancy Grace Roman Space Telescope
! aperture 2.4
! design Reflector
! detector HgCdTe
# comment
! line Archival public commissioning data, programs {programs}, Wide Field Instrument
! line Filters {filters}; {source}
! line WCS fit to Gaia DR3 (romancal 1.2.0 tweakreg default), rms 0.01 arcsec
! line Times are mid-exposure; rms includes a 0.10 arcsec floor"""

COLS = ['permID', 'provID', 'trkSub', 'mode', 'stn', 'sys', 'ctr', 'pos1', 'pos2', 'pos3', 'obsTime', 'ra', 'dec', 'rmsRA', 'rmsDec', 'astCat', 'notes']


def rows(df):
    df = df.sort_values(['name', 't_mid']).reset_index(drop=True)
    P = roman_geocentric(df.t_mid.values)
    t = Time(df.t_mid.values, format='mjd', scale='utc').isot
    rms = np.sqrt(0.10 ** 2 + (0.15 / df.snr.values) ** 2)
    if 'rms' in df: rms = np.where(df.rms.notna(), df.rms.values, rms)
    out = []
    for i, r in df.iterrows():
        num = r['number']
        perm = str(int(num)) if pd.notna(num) else ''
        trk = str(r['trksub']) if 'trksub' in r and pd.notna(r['trksub']) else ''
        prov = '' if perm or trk else str(r['name'])
        note = str(r['notes']) if 'notes' in r and pd.notna(r['notes']) else ''
        ts = t[i]; sec = float(ts[17:]); ts = f'{ts[:17]}{sec:05.2f}Z'
        out.append([perm, prov, trk, 'CCD', '289', 'ICRF_KM', '399', f'{P[i, 0]:.3f}', f'{P[i, 1]:.3f}', f'{P[i, 2]:.3f}', ts,
                    f'{r.ra_obs:.7f}', f'{r.dec_obs:.7f}', f'{rms[i]:.3f}', f'{rms[i]:.3f}', 'Gaia3', note])
    return out


def to_psv(R, header):
    w = [max(len(c), *(len(x[j]) for x in R)) for j, c in enumerate(COLS)]
    lines = [header, '|'.join(c.ljust(w[j]) for j, c in enumerate(COLS))]
    lines += ['|'.join(x[j].rjust(w[j]) for j in range(len(COLS))) for x in R]
    return '\n'.join(lines) + '\n'


def to_xml(R, header):
    from xml.sax.saxutils import escape
    hd = [l for l in header.splitlines()]
    def val(key): return [l[2:].split(' ', 1)[1] for l in hd if l.startswith('! ' + key + ' ')]
    comments = ''.join(f'<line>{escape(l[7:])}</line>' for l in hd if l.startswith('! line '))
    s = ['<?xml version="1.0" encoding="UTF-8"?>', '<ades version="2022">', '<obsBlock>', '<obsContext>',
         '<observatory><mpcCode>289</mpcCode></observatory>',
         f'<submitter><name>{escape(val("name")[0])}</name></submitter>',
         f'<measurers><name>{escape(val("name")[1])}</name></measurers>',
         f'<observers><name>{escape(val("name")[2])}</name></observers>',
         '<telescope><name>Nancy Grace Roman Space Telescope</name><aperture>2.4</aperture><design>Reflector</design><detector>HgCdTe</detector></telescope>',
         f'<comment>{comments}</comment>', '</obsContext>', '<obsData>']
    for x in R:
        f = ''.join(f'<{c}>{v}</{c}>' for c, v in zip(COLS, x) if v != '')
        s.append(f'<optical>{f}</optical>')
    s += ['</obsData>', '</obsBlock>', '</ades>']
    return '\n'.join(s) + '\n'


def validate(xml_path, xsd=f'{W}/ades_xsd/submit.xsd'):
    from lxml import etree
    schema = etree.XMLSchema(etree.parse(xsd))
    doc = etree.parse(xml_path)
    ok = schema.validate(doc)
    return ok, [str(e) for e in schema.error_log][:5]


def build(csvs, stem, programs, comment=None, source='positions from romancal level 2 source catalogs'):
    df = pd.concat([pd.read_csv(c if c.startswith('/') else f'{W}/{c}') for c in csvs], ignore_index=True)
    df = df.drop_duplicates(['name', 't_mid'])
    header = HEADER.format(programs=programs, filters=' '.join(sorted(df.filt.unique())), source=source)
    assert all(len(l) <= 107 for l in header.splitlines() if l.startswith('! line ')), 'comment line over 100 chars'
    if comment: header = header.replace('! line Filters', comment + '\n! line Filters', 1)
    R = rows(df)
    open(f'{W}/{stem}.psv', 'w').write(to_psv(R, header))
    open(f'{W}/{stem}.xml', 'w').write(to_xml(R, header))
    ok, err = validate(f'{W}/{stem}.xml')
    print(f'{stem}: {len(R)} positions of {df.name.nunique()} objects ({df.number.notna().groupby(df.name).first().sum()} numbered); schema valid: {ok} {err}', flush=True)
    return df
