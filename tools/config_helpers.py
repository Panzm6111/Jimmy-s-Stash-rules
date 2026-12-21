"""Shared current-config serialization, rule expansion and script URL helpers.

This module does not build a second Stash installation or legacy ZIP package.
"""
import copy
import hashlib
import json
import yaml
from validate import ROOT, RAW, RULE_KINDS, load, local_public_path
from build_ad_scripts import VERSION as SCRIPT_VERSION

class ConfigDumper(yaml.SafeDumper): pass

def config_stamp(config):
    """Stable across line endings and key ordering. Sequence order is significant."""
    raw = json.dumps(config, sort_keys=True, ensure_ascii=False, separators=(',', ':'))
    return '# CONFIG ' + hashlib.sha256(raw.encode('utf-8')).hexdigest()[:16] + '\n'

def dump(data):
    return yaml.dump(data, Dumper=ConfigDumper, allow_unicode=True, sort_keys=False, width=120)

def flatten(config, keep_providers=()):
    result = copy.deepcopy(config)
    providers = result.pop('rule-providers', {})
    retained = {k:v for k,v in providers.items() if k in keep_providers}
    if retained: result['rule-providers'] = retained
    dns_policy = result.get('dns', {}).get('nameserver-policy', {})
    rules = []
    for rule in result['rules']:
        fields = rule.split(',')
        if fields[0] == 'RULE-SET':
            if fields[1] in retained:
                rules.append(rule)
                continue
            provider = providers[fields[1]]
            servers = dns_policy.pop('rule-set:' + fields[1], None)
            for entry in load(local_public_path(provider['url']))['payload']:
                parts = entry.split(',')
                if parts[0] not in RULE_KINDS: raise ValueError('unsupported classical rule')
                # A payload's optional no-resolve follows the policy in flat rules.
                options = list(dict.fromkeys(parts[2:] + fields[3:]))
                rules.append(','.join(parts[:2] + [fields[2]] + options))
                if servers and parts[0] in ('DOMAIN', 'DOMAIN-SUFFIX'):
                    host = ('+.' if parts[0] == 'DOMAIN-SUFFIX' else '') + parts[1]
                    dns_policy.setdefault(host, servers.copy())
        else:
            rules.append(rule)
            if fields[0] == 'MATCH': break  # later rules were already unreachable
    result['rules'] = list(dict.fromkeys(rules))
    return result

def script_references(config):
    """Keep native URL providers; content-only lacks the sources named by the reported core error."""
    result = copy.deepcopy(config)
    for name, provider in result.get('script-providers', {}).items():
        url = provider.get('url', '')
        if not url.startswith(RAW): raise ValueError('non-project script source')
        path = ROOT / local_public_path(url)
        if path.parent != ROOT / 'scripts/ads' or path.suffix != '.js': raise ValueError('unexpected script path')
        if not path.is_file(): raise ValueError('missing script source')
        if set(provider) != {'url', 'interval'} or provider['interval'] != 86400:
            raise ValueError('unexpected script provider declaration')
        provider['url'] = RAW + path.relative_to(ROOT).as_posix() + '?v=' + SCRIPT_VERSION
    # Names in imported profiles and the corresponding HTTP invocations must
    # change together. Preserve upstream URLs and the module identifiers.
    providers = result.get('script-providers', {})
    if providers:
        aliases = {name: name.removeprefix('jimmy_') for name in providers}
        if not all(aliases.values()) or len(set(aliases.values())) != len(aliases):
            raise ValueError('ambiguous script names')
        for call in result['http']['script']:
            call['name'] = aliases[call['name']]
        result['script-providers'] = {aliases[k]: v for k, v in providers.items()}
    if 'mitm' in result.get('http', {}):
        result['http']['mitm'] = list(dict.fromkeys(result['http']['mitm']))
    return result
