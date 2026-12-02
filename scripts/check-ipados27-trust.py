#!/usr/bin/env python3
"""Check the exact original 24A446 modules and their DarwinBoot bundle."""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import tomllib


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--board', required=True, type=Path)
    parser.add_argument('--bundle', required=True, type=Path)
    args = parser.parse_args()
    board = tomllib.loads(args.board.read_text(encoding='utf-8'))
    report = json.loads(args.bundle.with_suffix(args.bundle.suffix + '.json').read_text(encoding='utf-8'))
    wanted = [
        ('043-68950-668.dmg.aea.trustcache', 'dc3642e0b44bcb3912126b19770cffcf07b9fb40f7196df32d54bb54acc0550a'),
        ('043-69086-713.dmg.aea.trustcache', '34d6186ffd6278b66ac06c9b86961ba3dd195bd120ce2b8278c0f89d48eda7db'),
    ]
    data = args.bundle.read_bytes()
    if len(data) < 12 or struct.unpack_from('<3I', data) != (2, 12, 85164):
        raise SystemExit('Unexpected bundle module count/offsets')
    for path, (name, digest) in zip(report['inputs'], wanted, strict=True):
        source = Path(path)
        if source.name != name or hashlib.sha256(source.read_bytes()).hexdigest() != digest:
            raise SystemExit(f'Unexpected original trust module: {source}')
    digest = hashlib.sha256(data).hexdigest()
    if (report['modified'] is not False or report['entries'] != [3547, 130]
            or report['bundle_sha256'] != digest or digest not in board['payload']['trust_cache_sha256']):
        raise SystemExit('Trust bundle does not match the board allow-list and original module report')
    print(f'24A446: 2 unchanged modules, 3677 entries, {len(data)} bytes, SHA-256 {digest}')


if __name__ == '__main__':
    main()
