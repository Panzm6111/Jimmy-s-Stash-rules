"""Replay changed public domain values without sending requests to their hosts."""
from collections import defaultdict
import hashlib
from pathlib import Path

from airports import PROFILES
import yaml

from validate import RAW, UniqueLoader
from verify_subscriptions import parsed_rules


BOUNDARY = (
    'First domain policy for changed DOMAIN and DOMAIN-SUFFIX values only. '
    'Suffixes are tested at their apex, not at every subdomain. Keywords can match '
    'these samples but are not sample hosts. No IP, GEOIP, DNS, HTTP, saved '
    'selections, final exits or app traffic are evaluated.'
)


def _decisions(rules, providers, hosts):
    """Index only candidate hosts. Walk the ordered rules once per replay."""
    suffixes = defaultdict(list)
    for host in hosts:
        labels = host.split('.')
        for i in range(len(labels)):
            suffixes['.'.join(labels[i:])].append(host)
    hits = {}
    for route in rules:
        kind, value, *tail = route.split(',')
        if kind == 'MATCH':
            for host in hosts:
                hits.setdefault(host, ('MATCH', value))
            return hits
        name = value if kind == 'RULE-SET' else 'inline'
        entries = providers[value] if kind == 'RULE-SET' else (route,)
        target = (name, tail[0])
        for entry in entries:
            op, pattern, *_ = entry.split(',', 2)
            pattern = pattern.lower()
            if op == 'DOMAIN' and pattern in hosts:
                hits.setdefault(pattern, target)
            elif op == 'DOMAIN-SUFFIX':
                # A later occurrence of this suffix cannot win for any host.
                for host in suffixes.pop(pattern, ()):
                    hits.setdefault(host, target)
            elif op == 'DOMAIN-KEYWORD':
                # Only keyword rules need a substring search.
                for host in hosts:
                    if pattern in host:
                        hits.setdefault(host, target)
    raise ValueError('Missing final MATCH policy')


def replay(rules, before, after):
    """One sample per distinct changed domain in providers used by this profile."""
    hosts = set()
    for name, old in before.items():
        if old is after[name]:
            continue
        for entry in set(old).symmetric_difference(after[name]):
            kind, value, *_ = entry.split(',', 2)
            if kind in {'DOMAIN', 'DOMAIN-SUFFIX'}:
                hosts.add(value.lower().rstrip('.'))
    if not hosts:
        return dict(domains=0, changed=0, changes=[])
    left = _decisions(rules, before, hosts)
    right = _decisions(rules, after, hosts)
    changes = []
    for host in sorted(hosts):
        old_source, old_policy = left[host]
        new_source, new_policy = right[host]
        if old_policy != new_policy:
            changes.append(dict(host=host, before=old_policy, after=new_policy,
                                before_provider=old_source, after_provider=new_source))
    return dict(domains=len(hosts), changed=len(changes), changes=changes)


def audit_changes(root, usable, *, verified_payloads=None):
    """Read only the checked direct caches and reviewed rule snapshots, once per URL."""
    root = Path(root).resolve()
    checked = {item['url']: item for item in usable}
    if len(checked) != len(usable):
        raise ValueError('Duplicate checked direct source')
    if verified_payloads is not None and set(verified_payloads) != set(checked):
        raise ValueError('Incomplete public snapshot')
    snapshots, live, profiles = {}, {}, []
    for filename, _ in PROFILES:
        config = yaml.load((root / filename).read_bytes(), Loader=UniqueLoader)
        before, after = {}, {}
        for name, provider in config['rule-providers'].items():
            url = provider['url']
            if url.startswith(RAW):
                relative = url[len(RAW):]
            else:
                item = checked.get(url)
                if not item or item['behavior'] != provider['behavior']:
                    raise ValueError('Missing or inconsistent checked direct source')
                relative = item['snapshot']
                if url not in live:
                    if verified_payloads is None:
                        path = (root / item['cached_file']).resolve()
                        if not path.is_relative_to(root / '.local' / 'direct-sources'):
                            raise ValueError('Unexpected direct source location')
                        raw = path.read_bytes()
                    else:
                        # The caller has already pinned the snapshot and supplied the bytes.
                        # Keep the same per-source hash check. Never accept alternate paths.
                        raw = verified_payloads[url]
                        if not isinstance(raw, bytes):
                            raise ValueError('Expected public snapshot bytes')
                    if hashlib.sha256(raw).hexdigest() != item['sha256']:
                        raise ValueError('Direct source changed after verification')
                    live[url] = parsed_rules(raw, provider['behavior'])
            if url not in snapshots:
                path = (root / relative).resolve()
                if not path.is_relative_to(root / 'rules'):
                    raise ValueError('Unexpected rule snapshot location')
                snapshots[url] = yaml.load(path.read_bytes(), Loader=UniqueLoader)['payload']
            before[name] = snapshots[url]
            after[name] = live.get(url, before[name])
        profiles.append(dict(profile=filename, **replay(config['rules'], before, after)))
    if set(checked) != set(live):
        raise ValueError('Unused checked direct source')
    return dict(boundary=BOUNDARY, sources=len(live), profiles=profiles)
