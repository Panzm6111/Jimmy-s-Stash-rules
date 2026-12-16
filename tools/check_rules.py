"""Shared offline checks for both rule workflows. Never refresh or publish."""
import argparse
import re
import yaml
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
BEFORE = ('maintenance', 'private_config')
AFTER = ('clash', 'community', 'subscriptions', 'subscription_health', 'route_delta', 'openai_voice')


def release_identity():
    from config_helpers import config_stamp
    from service_health import CLASH_ROUTING_VERSION, STASH_ROUTING_VERSION
    if CLASH_ROUTING_VERSION != STASH_ROUTING_VERSION:
        raise ValueError('Routing release differs between clients')
    version = CLASH_ROUTING_VERSION
    for filename in ('config/stash.yaml', 'config/clash-verge-auto.yaml'):
        source = (ROOT / filename).read_text(encoding='utf8')
        markers = re.findall(r'^# JIMMY-ROUTING (ROUTE-[0-9.]+)', source, re.M)
        stamp = config_stamp(yaml.safe_load(source)).strip()
        if markers != [version] or re.findall(r'^# JIMMY-CONFIG .*$', source, re.M) != [stamp]:
            raise ValueError('Wrong routing version or configuration checksum: ' + filename)
        print(filename, version, stamp, flush=True)
    for filename in ('README.md', 'docs/AI-COVERAGE.md', 'docs/ROUTING.md', 'docs/SUBSCRIBE.md'):
        if version not in (ROOT / filename).read_text(encoding='utf8')[:500]:
            raise ValueError('Stale release reference: ' + filename)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--phase', choices=['before', 'after', 'all'], default='all')
    phase = parser.parse_args().phase
    suites = {'before': BEFORE, 'after': AFTER, 'all': BEFORE + AFTER}[phase]
    for name in suites:
        test = f'test_{name}.py'
        if not (ROOT/'tests'/test).is_file():
            raise FileNotFoundError(test)
        subprocess.run([sys.executable, '-X', 'utf8', '-B', '-m', 'unittest', 'discover',
                        '-s', 'tests', '-p', test, '-v'], cwd=ROOT, check=True)
    if phase != 'before':
        release_identity()
        subprocess.run([sys.executable, '-X', 'utf8', '-B', 'tools/validate.py'], cwd=ROOT, check=True)


if __name__ == '__main__':
    main()
