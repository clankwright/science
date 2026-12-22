"""Paths and helpers shared by the microlensing scripts. Run everything from the project root.

ROMAN_GC_WORK     large intermediate products (light-curve tables, forced photometry); default ./work
ROMAN_GC_SCRATCH  slimmed per-exposure catalogs, safe to delete; default $ROMAN_GC_WORK/scratch
"""
import importlib.util, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = os.environ.get('ROMAN_GC_WORK', os.path.join(ROOT, 'work'))
SCRATCH = os.environ.get('ROMAN_GC_SCRATCH', os.path.join(W, 'scratch'))
for d in (f'{W}/lc', SCRATCH): os.makedirs(d, exist_ok=True)

def src(name):
    """full path of a script given without folder, e.g. '19_lightcurves.py'"""
    for d in ('analysis', 'pipeline'):
        p = os.path.join(ROOT, d, name)
        if os.path.exists(p): return p
    raise FileNotFoundError(name)

def load(name, alias=None):
    """import a script whose file name starts with a number"""
    alias = alias or 's' + name.split('.')[0]
    if alias not in sys.modules:
        sp = importlib.util.spec_from_file_location(alias, src(name)); m = importlib.util.module_from_spec(sp); sys.modules[alias] = m; sp.loader.exec_module(m)
    return sys.modules[alias]
