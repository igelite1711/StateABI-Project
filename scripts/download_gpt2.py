"""Explicit online setup only; inference and validation never download anything."""
import argparse
import hashlib
from pathlib import Path
import urllib.request

from stateabi.gpt2 import read_pin, verified_bytes


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    pin = read_pin()
    args.out.mkdir(parents=True, exist_ok=True)
    if args.out.is_symlink():
        raise ValueError('Model destination cannot be a symlink')
    for name, spec in pin['files'].items():
        dest = args.out / name
        if dest.exists():
            verified_bytes(args.out, name, spec)
            continue
        temporary = args.out / (name + '.part')
        url = f"https://huggingface.co/{pin['repository']}/resolve/{pin['revision']}/{name}?download=true"
        h, total = hashlib.sha256(), 0
        with temporary.open('xb') as output, urllib.request.urlopen(url, timeout=120) as response:
            while chunk := response.read(1024*1024):
                total += len(chunk)
                if total > spec['size']:
                    raise ValueError('Download exceeds pinned size')
                h.update(chunk)
                output.write(chunk)
        if total != spec['size'] or h.hexdigest() != spec['sha256']:
            raise ValueError('Download differs from pinned digest; partial retained')
        temporary.rename(dest)
        print(f'Verified {name}', flush=True)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
