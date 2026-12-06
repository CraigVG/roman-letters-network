"""Rerun the pinned verifier with wave 15 as its read-only database and isolated output files."""
import argparse
import subprocess
import sys
from pathlib import Path

PIN = '43afb0d1e68a77db8d5a3cb5f73ba6ca8e9102b6'
BASE = '5425ed338b0f0f11ef6d80a80a044115012ac249'
ROUND = Path('directions/017-roman-letters-quality-audit/gross-sweep/round4B')


def pinned(repo, path):
    return subprocess.check_output(['git','-C',repo,'show',f'{PIN}:{ROUND/path}'])


def run(discovery, database_repo, scratch):
    db = database_repo/'data/roman_letters.db'
    sha = subprocess.check_output(['git','-C',database_repo,'rev-parse','HEAD'],text=True).strip()
    blob = subprocess.check_output(['git','-C',database_repo,'rev-parse',f'{BASE}:data/roman_letters.db'],text=True).strip()
    if sha!=BASE or subprocess.check_output(['git','hash-object',db],text=True).strip()!=blob:
        raise ValueError('The verifier requires the deployed wave 15 database')
    output = scratch/'verify_s1_s4'
    (output/'fixes').mkdir(parents=True,exist_ok=True)
    for n in (1,4):
        for p in (Path(f'slices/slice{n}.csv'),Path(f'slices/out_slice{n}/findings.csv')):
            destination = scratch/p
            destination.parent.mkdir(parents=True,exist_ok=True)
            destination.write_bytes(pinned(discovery,p))
    script = pinned(discovery,Path('verify_s1_s4/verify.py')).decode()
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
