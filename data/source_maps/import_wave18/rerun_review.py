"""Rerun the pinned verifier with wave 17 as its read-only database and isolated output files."""
import argparse
import subprocess
import sys
from pathlib import Path

PIN = 'c6243b4bb296f948af4a88b577dde137ab19b660'
BASE = '28252c02bc1c6230930216ee928572b5668fff7a'
ROUND = Path('directions/017-roman-letters-quality-audit/gross-sweep/round4B')


def pinned(repo, path):
    return subprocess.check_output(['git','-C',repo,'show',f'{PIN}:{ROUND/path}'])


def run(discovery, database_repo, scratch):
    db = database_repo/'data/roman_letters.db'
    sha = subprocess.check_output(['git','-C',database_repo,'rev-parse','HEAD'],text=True).strip()
    blob = subprocess.check_output(['git','-C',database_repo,'rev-parse',f'{BASE}:data/roman_letters.db'],text=True).strip()
    if sha!=BASE or subprocess.check_output(['git','hash-object',db],text=True).strip()!=blob:
        raise ValueError('The verifier requires the deployed wave 17 database')
    output = scratch/'round4B/verify_s2_s7'
    (output/'fixes').mkdir(parents=True,exist_ok=True)
    for n, archive in ((2,'round4B'),(7,'round4A')):
        for p in (Path(f'slices/slice{n}.csv'),Path(f'slices/out_slice{n}/findings.csv')):
            destination = scratch/archive/p
            destination.parent.mkdir(parents=True,exist_ok=True)
            source = ROUND.parent/archive/p
            destination.write_bytes(subprocess.check_output(['git','-C',discovery,'show',f'{PIN}:{source}']))
    script = pinned(discovery,Path('verify_s2_s7/verify.py')).decode()
    selector = "repo = Path.home() / 'Documents/GitHub/roman-letters-wave14'"
    if script.count(selector)!=1:
        raise ValueError('Unexpected database selector')
    (output/'verify.py').write_text(script.replace(selector,'repo = Path('+repr(str(database_repo))+')'))
    subprocess.run([sys.executable,'-B',output/'verify.py'],check=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('discovery','database_repo','scratch'):
        parser.add_argument(name,type=Path)
    args=parser.parse_args()
    run(args.discovery.resolve(),args.database_repo.resolve(),args.scratch.resolve())
