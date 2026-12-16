"""Offline replication from repository data. Run from any working directory."""
import argparse
import os
from pathlib import Path
import subprocess
import sys

root = Path(__file__).resolve().parents[1]
work = root / 'work'
def run(*args, **kwargs):
    print('Running', *args[1:], flush=True)
    subprocess.run(args, cwd=root, check=True, **kwargs)

def py(path):
    run(sys.executable, '-B', path)

def compare(first, other):
    if first.read_bytes() != other.read_bytes():
        raise ValueError(f'Rebuilt and archived tables differ: {first.name}')

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--plots', action='store_true', help='Render all 16 scripts using the archived CSVs.')
    parser.add_argument('--stats', action='store_true', help='Run all five R analyses including regression refits.')
    args=parser.parse_args()
    os.environ.setdefault('MPLBACKEND','Agg')
    os.environ.setdefault('MPLCONFIGDIR',str(work/'matplotlib'))
    py('verify_release.py')
    for path in ['analysis/check_results.py','evaluation/scoring/from_labels.py',
                 'analysis/validation/repeat.py','analysis/validation/expert.py',
                 'analysis/stats/g400_split_check_20261119.py']:
        py(path)
    for step in ['prep','build_strata','prep_facts','prep_paired']:
        py(f'analysis/prepare/{step}.py')
    for f in (root/'analysis/inputs').glob('*.csv'):
        compare(f,work/'analysis'/f.name)
    if args.stats:
        dest=work/'statistics'
        dest.mkdir(parents=True,exist_ok=True)
        for f in sorted((root/'analysis/stats').glob('*.R')):
            with (dest/(f.stem+'.txt')).open('w') as out:
                run('Rscript','--vanilla',f,stdout=out,stderr=subprocess.STDOUT)
    exports=root/'figures/export'
    for path in [*sorted((exports/'fig5_stage1').glob('*.py')),*sorted(exports.glob('*.py'))]:
        py(path)
    for f in (root/'figures/data').glob('*.csv'):
        compare(f,work/'exports'/f.name)
    print('All 5 analysis inputs and 17 figure tables match the frozen bytes.')
    if args.plots:
        for path in sorted((root/'figures').glob('*.py')):
            if path.name != 'build_figures.py':
                py(path)
        py('figures/build_figures.py')
    print('Offline replication completed. Outputs are under work/.')

if __name__=='__main__':
    main()
