#!/usr/bin/env python3
"""Preview or apply two-backup retention after a verified Roman Letters release."""
import argparse
from datetime import datetime
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import shlex
import shutil
import stat
import subprocess
import sys
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

ROOTS = {
    'romanletters.org': Path('/var/www/lateromanletters.org'),
    'scholarly.romanletters.org': Path('/var/www/scholarly.romanletters.org'),
}
BACKUP = re.compile(r'public_html\.bak-wave\d+(?:-[a-z0-9]+)*-[0-9a-f]{7,40}')


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def sample(checks, host):
    for check in checks:
        url = urlsplit(check['url'])
        if (url.scheme == 'https' and url.netloc == host and check['status'] == 200
                and re.fullmatch(r'/letters/(?:[\w.-]+/){1,2}', url.path)
                and re.fullmatch('[a-f0-9]{64}', check['sha256'])):
            return {'url': check['url'], 'file': url.path.strip('/') + '/index.html', 'sha256': check['sha256']}
    raise ValueError(f'Missing successful live reader check for {host}')


def configuration(receipt_path):
    history = {}
    current = None
    packets = Path(__file__).resolve().parents[1] / 'data/source_maps'
    for path in packets.glob('import_wave*/**/deployment.json'):
        receipt = json.loads(path.read_text())
        if not any(c.get('status') == 200 for c in receipt.get('before_live', [])) or not receipt.get('after_live'):
            continue
        for host, root in ROOTS.items():
            backup = Path(receipt['backups'][host])
            if backup.parent != root or not BACKUP.fullmatch(backup.name):
                continue
            key = str(backup)
            require(key not in history, f'Duplicate backup in receipts: {key}')
            history[key] = dict(time=datetime.fromisoformat(receipt['verified_utc']).timestamp(),
                                files=receipt['prior_manifest']['files'], size=receipt['prior_manifest']['bytes'],
                                sample=sample(receipt['before_live'], host))
        if path.resolve() == receipt_path.resolve():
            require(receipt['validator']['after']['ERRORS'] == 0, 'Validator errors')
            current = dict(backups=receipt['backups'], samples={h:sample(receipt['after_live'], h) for h in ROOTS})
    require(current and all(p in history for p in current['backups'].values()), 'Unknown release receipt')
    return dict(current=current, history=history)


def identity(path):
    info = path.lstat()
    require(stat.S_ISDIR(info.st_mode) and path.resolve(strict=True) == path, f'Expected physical directory: {path}')
    return info.st_dev, info.st_ino


def available(path):
    fs = os.statvfs(path)
    return fs.f_bavail * fs.f_frsize


def check_live(config):
    for host, root in ROOTS.items():
        check = config['current']['samples'][host]
        page = root / 'public_html' / check['file']
        require(hashlib.sha256(page.read_bytes()).hexdigest() == check['sha256'], f'Live root differs: {page}')
        with urlopen(Request(check['url'], headers={'Cache-Control':'no-cache'}), timeout=30) as res:
            require(res.status == 200 and res.url == check['url']
                    and hashlib.sha256(res.read()).hexdigest() == check['sha256'], f'Live HTTPS differs: {check["url"]}')


def inspect_backup(path, receipt):
    check = receipt['sample']
    require(hashlib.sha256((path/check['file']).read_bytes()).hexdigest() == check['sha256'], f'Backup witness differs: {path}')
    # Compare the complete file count and logical size to the backed-up export.
    # st_blocks counts allocated space in 512-byte units, including directories.
    count = logical = 0
    allocated = path.stat().st_blocks * 512
    pending = [path]
    while pending:
        with os.scandir(pending.pop()) as entries:
            for entry in entries:
                info = entry.stat(follow_symlinks=False)
                allocated += info.st_blocks * 512
                if stat.S_ISDIR(info.st_mode):
                    pending.append(entry.path)
                else:
                    require(stat.S_ISREG(info.st_mode), f'Unexpected non-regular file: {entry.path}')
                    count += 1
                    logical += info.st_size
    require((count, logical) == (receipt['files'], receipt['size']), f'Backup inventory differs: {path}')
    return allocated


def inventory(config):
    mounts = {line.split()[4] for line in Path('/proc/self/mountinfo').read_text().splitlines()}
    protected = {identity(root/'public_html') for root in ROOTS.values()}
    rows = []
    for host, root in ROOTS.items():
        identity(root)
        names = list(root.glob('public_html.bak-*'))
        verified = []
        for path in names:
            key = str(path)
            require(BACKUP.fullmatch(path.name) and key in config['history'], f'Unrecognized backup: {path}')
            dev, ino = identity(path)
            require((dev, ino) not in protected and dev == root.stat().st_dev, f'Unsafe directory: {path}')
            require(not any(m == key or m.startswith(key+'/') for m in mounts), f'Mounted backup content: {path}')
            receipt = config['history'][key]
            verified.append((receipt['time'], key, dev, ino, inspect_backup(path, receipt)))
        verified.sort(reverse=True)
        require(verified and verified[0][1] == config['current']['backups'][host], f'Expected newest backup missing or superseded: {host}')
        require(len({row[0] for row in verified}) == len(verified), f'Ambiguous backup order: {host}')
        for i, (_, key, dev, ino, size) in enumerate(verified):
            rows.append(dict(path=key, action='keep' if i<2 else 'delete', bytes=size, device=dev, inode=ino))
    return rows


def run_remote(config, apply, expected):
    with open('/tmp/romanletters-static-release.lock', 'a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        rows = inventory(config)
        check_live(config)
        token = hashlib.sha256(json.dumps(rows, sort_keys=True).encode()).hexdigest()
        require(not expected or token == expected, 'Inventory changed since preview')
        before = available('/var/www')
        print(json.dumps(dict(plan=rows, token=token, available_before=before)), flush=True)
        if not apply:
            return
        require(shutil.rmtree.avoids_symlink_attacks, 'Requires fd-based rmtree')
        for row in rows:
            if row['action'] == 'delete':
                path = Path(row['path'])
                require(identity(path) == (row['device'], row['inode']), f'Backup replaced: {path}')
                shutil.rmtree(path)
                print(json.dumps(dict(deleted=str(path))), flush=True)
        for root in ROOTS.values():
            retained = {r['path'] for r in rows if r['action']=='keep' and Path(r['path']).parent==root}
            require(retained == {str(p) for p in root.glob('public_html.bak-*')}, f'Retention mismatch: {root}')
        check_live(config)
        print(json.dumps(dict(available_after=available('/var/www'), live_verified=list(ROOTS))), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('receipt', type=Path)
    parser.add_argument('--apply', action='store_true')
    parser.add_argument('--expect-plan', help='Require the same inventory token as the dry run')
    args = parser.parse_args()
    config = configuration(args.receipt)
    # Send fixed program text and JSON separately. No receipt values enter the shell command.
    source = Path(__file__).read_text()
    subprocess.run(['ssh', 'cvg-primary', 'python3 -c '+shlex.quote(source)+' --remote'], check=True,
                   input=json.dumps(dict(config=config, apply=args.apply, expected=args.expect_plan)), text=True)


if __name__ == '__main__':
    if sys.argv[1:] == ['--remote']:
        run_remote(**json.load(sys.stdin))
    else:
        main()
