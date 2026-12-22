#!/usr/bin/env python3
"""Generate both Clash remote profiles from the maintained Stash routing source."""
import argparse, copy, hashlib
from pathlib import Path
import yaml
import cat_pools
from airports import NCLOUD_STASH, NCLOUD_CLASH, CAT_STASH, CAT_CLASH
from config_helpers import config_stamp
from service_health import ENDPOINTS, CLASH_ROUTING_VERSION
from curated_pools import LEAF_MEMBERS, CLASH_CHECK_INTERVAL, MANUAL_CHECK_INTERVAL, tolerance_ms
from stash_ai_guard import AI_RESOLVERS, paired_ai_dns_policy
ROOT=Path(__file__).resolve().parents[1]
AIRPORT_INFO_EXCLUDE=r'(?i)(请勿连接|跳转域名)'
DOWNLOAD_GROUP='订阅更新'
RULE_DOWNLOAD='规则下载'
# Review each airport against actual parallel rule downloads. This is
# intentionally independent of the airport subscription and user traffic.
RULE_EXITS = {
    'cat': ('🇯🇵|日本原生-IEPL 02', '🇺🇸|美国-IEPL 02'),
    'ncloud': ('日本 B', 'HKG M', '美国 E'),
}

def remote_profile(source, cat=False):
    """Full remotely replaceable structure; only the airport URL belongs in local Merge."""
    result=copy.deepcopy(source)
    result.update(global_merge(source, cat, prefix=''))
    # Restrict the published pool to the active airport, including when a
    # private merge imports additional sources with identically named nodes.
    airport_only = set(LEAF_MEMBERS)
    for group in result['proxy-groups']:
        if group['name'] in airport_only or (cat and group.get('include-all')):
            group.pop('include-all')
            group['use'] = ['机场']
    # Route AI lookups through the same group as their connections.
    # Node hostnames must resolve independently before that proxy can connect.
    dns = result['dns']
    dns.setdefault('proxy-server-nameserver', list(dns['nameserver']))
    dns.setdefault('nameserver-policy', {}).update(paired_ai_dns_policy(
        source['rules'], [url + '#AI组' for url in AI_RESOLVERS]))
    # Share only the reviewed domain layer. Keep Stash's path exceptions and
    # last-resort phone list out of Mihomo, which has no HTTP response handlers.
    removed={'广告路径例外','手机广告补充'}
    result['rules']=[r for r in result['rules'] if not (r.startswith('RULE-SET,') and r.split(',')[1] in removed)]
    for name in removed:del result['rule-providers'][name]
    from provider_sources import plan
    result['rule-providers']['基础广告'].update({k:plan()['clash_basic_ads'][k] for k in ('url','behavior','format')})
    result['profile']={'store-selected':True}
    # Local payload/cache bootstraps this pool when the subscription needs a proxy.
    # Keep download failover independent of the user's manual/AI/social selections.
    manual=next(g for g in result['proxy-groups'] if g['name']=='手动节点')
    result['proxy-groups'].append({'name':DOWNLOAD_GROUP,'type':'fallback','use':['机场'],
        'filter':manual['filter'],'url':'https://www.gstatic.com/generate_204',
        'interval':300,'lazy':False,'timeout':5000,'max-failed-times':1,
        'empty-fallback':'REJECT','hidden':True})
    result['proxy-providers']['机场']['proxy']=DOWNLOAD_GROUP
    # The provider schedules generic checks as well as distinct URL tasks registered by its groups.
    result['proxy-providers']['机场']['health-check'].update(
        enable=True, url='https://www.gstatic.com/generate_204', interval=CLASH_CHECK_INTERVAL, lazy=False, timeout=5000, **{'expected-status':204})
    result['proxy-groups'][-1]['expected-status']=204
    from curated_pools import name_filter
    exits = RULE_EXITS['cat' if cat else 'ncloud']
    result['proxy-groups'].append({
        'name': RULE_DOWNLOAD, 'type': 'fallback', 'use': ['机场'],
        'filter': name_filter(exits, reject=False), 'empty-fallback': 'REJECT',
        'hidden': False, 'lazy': True, 'max-failed-times': 1,
        'url': 'https://www.gstatic.com/generate_204', 'expected-status': 204,
        'interval': CLASH_CHECK_INTERVAL, 'timeout': 5000,
    })
    for provider in result['rule-providers'].values():
        provider['proxy'] = RULE_DOWNLOAD
    # Airports may vary subscription format by User-Agent.
    # Request the same Clash YAML representation as the supported desktop client.
    result['proxy-providers']['机场']['header']={'User-Agent':['clash-verge/v2.5.8']}
    result['proxy-providers']['机场']['exclude-filter']=AIRPORT_INFO_EXCLUDE
    if cat:
        # A provider can temporarily lose the preferred exit. Never use
        # DIRECT or the whole airport in its place.
        for g in list(result['proxy-groups']):
            if g['name'] in cat_pools.AI_MANUAL:
                preferred = '首选 · ' + g['name']
                result['proxy-groups'].append(dict(g, name=preferred))
                for key in ('use', 'filter', 'tolerance'):
                    g.pop(key)
                g.update(type='fallback', proxies=[preferred, cat_pools.TOP])
    return result

def global_merge(source, cat=False, prefix='Jimmy · '):
    """The retired overlay keeps its collision namespace. Published profiles use short names."""
    endpoints = dict.fromkeys((cat_pools.TOP, *cat_pools.TIERS, *cat_pools.AI_MANUAL), ENDPOINTS['美国优先']) if cat else ENDPOINTS
    overlay={key:copy.deepcopy(source[key]) for key in ('proxy-groups','rule-providers','rules')}
    names={group['name']:prefix+group['name'] for group in overlay['proxy-groups']}
    for group in overlay['proxy-groups']:
        original=group['name']
        if original == '最优速组' or original in endpoints:
            # Share the pool schedule. Dial failures can trigger checks independently.
            group['interval']=MANUAL_CHECK_INTERVAL if original in cat_pools.AI_MANUAL else CLASH_CHECK_INTERVAL
            group['max-failed-times']=1
        if 'use' in group:
            del group['use']
            group.update({'include-all':True,'empty-fallback':'REJECT'})
            if group['type']=='url-test' or original=='手动节点':
                group['proxies']=[name for name in group.get('proxies',[]) if name!='REJECT']
                if not group['proxies']:del group['proxies']
        if group['type']=='url-test':
            # UI guard only: Mihomo's API can still pin a URLTest pool.
            group.update(hidden=True, tolerance=tolerance_ms(original), **{'expected-status':204})
        elif group['type']=='select' and original not in {'总代理','手动节点'}:
            # Only the general and manual selectors expose individual nodes.
            for key in ('include-all','empty-fallback','filter'):
                group.pop(key,None)
        if original in endpoints:
            group.update(url=endpoints[original], timeout=6000, **{'expected-status':200})
        group['name']=names[original]
        if 'proxies' in group:group['proxies']=[names.get(name,name) for name in group['proxies']]
    for index,rule in enumerate(overlay['rules']):
        parts=rule.split(',')
        if parts[0] not in {'RULE-SET','GEOIP','MATCH','DOMAIN','DOMAIN-SUFFIX','DOMAIN-KEYWORD','IP-CIDR','IP-CIDR6'}:
            raise ValueError('Review Merge target parsing for new rule kind')
        target=1 if parts[0]=='MATCH' else 2
        parts[target]=names.get(parts[target],parts[target])
        overlay['rules'][index]=','.join(parts)
    for name,provider in overlay['rule-providers'].items():
        provider.update(proxy=names['自动节点'],
                        path='./ruleset/profile-'+hashlib.sha256(name.encode()).hexdigest()[:12]+'.yaml')
    return overlay
def base_profile(cat=False):
    """Internal preparation model; never a second published configuration."""
    source=yaml.safe_load((ROOT/(CAT_STASH if cat else NCLOUD_STASH)).read_text(encoding='utf-8'))
    from stash_ai_guard import for_clash
    from validate import merged
    base = merged()
    if cat:
        base['proxy-groups'] = cat_pools.groups(base['proxy-groups'])
    source=for_clash(source, base)
    result={k:copy.deepcopy(v) for k,v in source.items() if k not in {'http','script-providers'}}
    result['mixed-port']=7890
    result['dns']['enable']=True
    result['proxy-providers']['机场']['path']='./providers/cat-airport.yaml' if cat else './providers/airport.yaml'
    for name,p in result['rule-providers'].items():
        p.update(type='http',format='yaml',interval=86400,
                 path='./ruleset/profile-'+hashlib.sha256(name.encode()).hexdigest()[:12]+'.yaml')
    assert result['rules']==source['rules'] and result['proxy-groups']==source['proxy-groups']
    return result

def render_profile(cat):
    from build_ad_scripts import VERSION
    result=base_profile(cat)
    remote_config=remote_profile(result, cat)
    label = 'Cat Rules' if cat else 'NCloud Rules'
    remote=(f'# {label} · Generated by tools/build_clash.py for Clash Verge.\n'
            f'# ROUTING {CLASH_ROUTING_VERSION}; curated AI and general pools; business selectors list groups.\n'
            f'# ADS {VERSION}; shared domain rules only, no MITM or scripts.\n'
            '# Import this URL as a remote profile; enable auto update, interval 1440 minutes.\n'
            '# Local profile Merge: private airport URL and personal settings only; no routing snapshot.\n'
            '# See docs/CLASH-VERGE.md. Do not upload your merged private configuration.\n'
            +config_stamp(remote_config)
            +yaml.safe_dump(remote_config,allow_unicode=True,sort_keys=False,width=120))
    return remote


def render():
    return {NCLOUD_CLASH: render_profile(False), CAT_CLASH: render_profile(True)}

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--write',action='store_true');args=parser.parse_args()
    drift=[]
    for name,body in render().items():
        path=ROOT/name
        if not path.exists() or path.read_text(encoding='utf-8')!=body:
            drift.append(name)
            if args.write:path.write_text(body,encoding='utf-8',newline='\n')
    print(str(len(drift))+' Clash files '+('written' if args.write else 'differ'))
    return 0 if args.write or not drift else 1
if __name__=='__main__':raise SystemExit(main())
