"""Explicit public subscription plan; no private inputs and no implicit URL fallback."""
import copy
import ipaddress
import json
from pathlib import Path
import yaml

ROOT=Path(__file__).resolve().parents[1]

def plan(root=ROOT):
    return json.loads((Path(root)/'research/subscription-plan.json').read_text(encoding='utf-8'))

def apply(config):
    result=copy.deepcopy(config)
    replacements=plan()['providers']
    providers={}
    for name,p in result['rule-providers'].items():
        for part in replacements.get(name,[dict(name=name,**p)]):
            value={k:v for k,v in p.items() if k not in {'behavior','format','url'}}
            value.update({k:part[k] for k in ('behavior','format','url') if k in part})
            providers[part['name']]=value
    result['rule-providers']=providers
    rules=[]
    for rule in result['rules']:
        fields=rule.split(',')
        if fields[0]=='RULE-SET' and fields[1] in replacements:
            rules.extend(','.join([fields[0],part['name'],*fields[2:]]) for part in replacements[fields[1]])
        else:rules.append(rule)
    result['rules']=rules
    return result

def reference_path(url,root=ROOT):
    value=plan(root)
    for part in [p for parts in value['providers'].values() for p in parts]+[value['clash_basic_ads']]:
        if part['url']==url:return part['snapshot']
    raise ValueError('URL absent from reviewed direct subscription plan')


def ai_snapshot_routes(config):
    """Route the last reviewed domain and voice-IP snapshots even with an empty client cache."""
    snapshots = {part['url']: part['snapshot'] for parts in plan()['providers'].values() for part in parts}
    existing = set(config['rules'])
    fallback = []
    for rule in config['rules']:
        fields = rule.split(',')
        if fields[0] != 'RULE-SET' or fields[2] != 'AI组':
            continue
        url = config['rule-providers'][fields[1]]['url']
        snapshot = yaml.safe_load((ROOT / snapshots[url]).read_text(encoding='utf-8'))
        for item in snapshot['payload']:
            kind, value, *options = item.split(',')
            if fields[1] == 'OpenAI语音':
                net = ipaddress.ip_network(value)
                if ((kind, net.prefixlen) not in {('IP-CIDR', 32), ('IP-CIDR6', 128)}
                        or not net.is_global or fields[3:] != ['no-resolve'] or options != ['no-resolve']):
                    raise ValueError(f'Unexpected voice endpoint: {item}')
            elif kind not in {'DOMAIN', 'DOMAIN-SUFFIX', 'DOMAIN-KEYWORD'} or not value or options:
                raise ValueError(f'Unexpected AI domain snapshot entry in {fields[1]}: {item}')
            routed = ','.join((kind, value, 'AI组', *options))
            if routed not in existing:
                fallback.append(routed)
                existing.add(routed)
    return fallback

def fixture_payload(classical,behavior):
    if behavior=='classical':return classical
    if behavior!='domain':raise ValueError('Unknown behavior')
    result=[]
    for rule in classical:
        kind,host=rule.split(',',1)
        if kind not in {'DOMAIN','DOMAIN-SUFFIX'}:raise ValueError('Non-domain fixture')
        result.append(('+.' if kind=='DOMAIN-SUFFIX' else '')+host)
    return result


def tiktok_douyin_overlap(tiktok, douyin):
    """Intersect explicit host/suffix coverage without promoting TikTok's keywords."""
    def domains(rules):
        return {tuple(rule.split(',', 1)) for rule in rules
                if rule.startswith(('DOMAIN,', 'DOMAIN-SUFFIX,'))}

    def covers(rule, other):
        kind, name = rule
        if kind == 'DOMAIN':
            return rule == other
        return other[1] == name or other[1].endswith('.' + name)

    overlap = set()
    domestic = domains(douyin)
    for social in domains(tiktok):
        for local in domestic:
            if covers(social, local):
                overlap.add(local)
            elif covers(local, social):
                overlap.add(social)
    return [','.join(rule) for rule in sorted(overlap)
            if not any(parent != rule and covers(parent, rule) for parent in overlap)]
