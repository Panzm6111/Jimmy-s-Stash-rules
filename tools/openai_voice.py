"""Convert the official ChatGPT Voice address feed into exact public host routes."""
from datetime import datetime
import hashlib
import ipaddress
import json
import urllib.request

import yaml

SOURCE = 'https://openai.com/chatgpt-voice.json'
OUTPUT = 'rules/vendor/ai-openai-voice.yaml'
MANIFEST = 'research/openai-voice-source.json'
MAX_BYTES = 512 * 1024


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def fetch():
    request = urllib.request.Request(SOURCE, headers={
        'User-Agent': 'Jimmy-public-rule-maintenance/1', 'Accept': 'application/json'})
    with urllib.request.build_opener(NoRedirect()).open(request, timeout=25) as response:
        if response.status != 200 or response.url != SOURCE:
            raise ValueError('Unexpected ChatGPT Voice address source')
        return response.read(MAX_BYTES + 1)


def unique_object(pairs):
    value = dict(pairs)
    if len(value) != len(pairs):
        raise ValueError('Duplicate ChatGPT Voice JSON key')
    return value


def convert(raw):
    if not 0 < len(raw) <= MAX_BYTES:
        raise ValueError('Empty or oversized ChatGPT Voice feed')
    source = json.loads(raw, object_pairs_hook=unique_object)
    if not isinstance(source, dict) or set(source) != {'creationTime', 'prefixes'}:
        raise ValueError('Unexpected ChatGPT Voice schema')
    if datetime.fromisoformat(source['creationTime']).utcoffset() is None:
        raise ValueError('Missing ChatGPT Voice time zone')
    prefixes = source['prefixes']
    if not isinstance(prefixes, list) or not 0 < len(prefixes) <= 8192:
        raise ValueError('Unexpected ChatGPT Voice prefix count')
    rules = set()
    for prefix in prefixes:
        if not isinstance(prefix, dict) or len(prefix) != 1:
            raise ValueError('Invalid ChatGPT Voice prefix record')
        key, value = next(iter(prefix.items()))
        if not isinstance(value, str) or '/' not in value or '%' in value:
            raise ValueError('Expected explicit ChatGPT Voice host prefix')
        network = ipaddress.ip_network(value, strict=True)
        addr = network.network_address
        if (key != f'ipv{network.version}Prefix' or network.prefixlen != network.max_prefixlen
                or not addr.is_global or addr.is_multicast or addr.is_reserved
                or (network.version == 6 and addr.ipv4_mapped is not None)):
            raise ValueError('Unexpected or non-public ChatGPT Voice host prefix')
        kind = 'IP-CIDR' if network.version == 4 else 'IP-CIDR6'
        rules.add(f'{kind},{network},no-resolve')
    if len(rules) != len(prefixes):
        raise ValueError('Duplicate ChatGPT Voice host prefix')
    rules = sorted(rules)
    body = (f'# Official ChatGPT Voice host addresses: {SOURCE}\n'
            + yaml.safe_dump({'payload': rules}, sort_keys=False))
    metadata = {
        'url': SOURCE, 'created_at': source['creationTime'],
        'source_sha256': hashlib.sha256(raw).hexdigest(),
        'output': OUTPUT, 'output_sha256': hashlib.sha256(body.encode()).hexdigest(),
        'retained': len(rules),
    }
    return rules, body, metadata
