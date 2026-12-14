#!/usr/bin/env python3
"""Generate the sole Clash remote profile from the maintained Stash routing source."""
import argparse, copy, hashlib
from pathlib import Path
import yaml
from config_helpers import pool_tolerance_ms, config_stamp
from service_health import ENDPOINTS, CLASH_ROUTING_VERSION
from curated_pools import MANUAL_DEFAULT, LEAF_MEMBERS, CLASH_CHECK_INTERVAL, AI_REGIONS
from stash_ai_guard import AI_RESOLVERS, paired_ai_dns_policy
ROOT=Path(__file__).resolve().parents[1]
AIRPORT_INFO_EXCLUDE=r'(?i)(请勿连接|跳转域名)'
DOWNLOAD_GROUP='Jimmy · 订阅更新'

def remote_profile(source):
    """Full remotely replaceable structure; only the airport URL belongs in local Merge."""
    result=copy.deepcopy(source)
    result.update(global_merge(source))
    # Restrict the published pool to the active airport, including when a
    # private merge imports additional sources with identically named nodes.
    airport_only = {'Jimmy · '+name for name in (*LEAF_MEMBERS, MANUAL_DEFAULT)}
    for group in result['proxy-groups']:
        if group['name'] in airport_only:
            group.pop('include-all')
            group['use'] = ['机场']
    # Route AI lookups through the same group as their connections.
    # Node hostnames must resolve independently before that proxy can connect.
    dns = result['dns']
    dns.setdefault('proxy-server-nameserver', list(dns['nameserver']))
    dns.setdefault('nameserver-policy', {}).update(paired_ai_dns_policy(
        source['rules'], [url + '#Jimmy · AI组' for url in AI_RESOLVERS]))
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
    manual=next(g for g in result['proxy-groups'] if g['name']=='Jimmy · 手动节点')
    result['proxy-groups'].append({'name':DOWNLOAD_GROUP,'type':'fallback','use':['机场'],
        'filter':manual['filter'],'url':'https://www.gstatic.com/generate_204',
        'interval':300,'lazy':False,'timeout':5000,'max-failed-times':1,
        'empty-fallback':'REJECT','hidden':True})
    result['proxy-providers']['机场']['proxy']=DOWNLOAD_GROUP
    # The provider schedules generic checks as well as distinct URL tasks registered by its groups.
    result['proxy-providers']['机场']['health-check'].update(
        enable=True, url='https://www.gstatic.com/generate_204', interval=60, lazy=False, timeout=5000, **{'expected-status':204})
    result['proxy-groups'][-1]['expected-status']=204
    # Airports may vary subscription format by User-Agent.
    # Request the same Clash YAML representation as the supported desktop client.
    result['proxy-providers']['机场']['header']={'User-Agent':['clash-verge/v2.5.8']}
    result['proxy-providers']['机场']['exclude-filter']=AIRPORT_INFO_EXCLUDE
    return result

def global_merge(source):
    """Pure overlay: keep the airport's node/provider and application settings."""
    overlay={key:copy.deepcopy(source[key]) for key in ('proxy-groups','rule-providers','rules')}
    names={group['name']:'Jimmy · '+group['name'] for group in overlay['proxy-groups']}
    for group in overlay['proxy-groups']:
        original=group['name']
        if original in LEAF_MEMBERS or original in (MANUAL_DEFAULT, 'AI组'):
            # Keep the desktop cadence the user already likes. Dial failures
            # trigger health checks independently of this scheduled interval.
            group['interval']=CLASH_CHECK_INTERVAL
        if 'use' in group:
            del group['use']
            group.update({'include-all':True,'empty-fallback':'REJECT'})
            if group['type']=='url-test' or original=='手动节点':
                group['proxies']=[name for name in group.get('proxies',[]) if name!='REJECT']
                if not group['proxies']:del group['proxies']
        if group['type']=='url-test':
            # UI guard only: Mihomo's API can still pin a URLTest pool.
            group.update(hidden=original not in ('AI组','TikTok'), tolerance=pool_tolerance_ms(original), **{'expected-status':204})
            if original == 'TikTok':
                # TikTok measures transport availability with a neutral target.
                group.update(timeout=5000, **{'max-failed-times':1})
        elif group['type']=='select' and original not in {'总代理','手动节点'}:
            # Only the general and manual selectors expose individual nodes.
            for key in ('include-all','empty-fallback','filter'):
                group.pop(key,None)
        if original in ENDPOINTS:
            group.update(url=ENDPOINTS[original], timeout=6000,
                         **{'expected-status':200}, **{'max-failed-times':1})
        # Mihomo 1.19.33 can reselect the first URLTest member on small
        # latency changes. Prefer the first healthy provider member for AI.
        if original in AI_REGIONS:
            group['type']='fallback'
            group.pop('tolerance',None)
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
                        path='./ruleset/jimmy-merge-'+hashlib.sha256(name.encode()).hexdigest()[:12]+'.yaml')
    return overlay
def base_profile():
    """Internal preparation model; never a second published configuration."""
    source=yaml.safe_load((ROOT/'config/stash.yaml').read_text(encoding='utf-8'))
    from stash_ai_guard import for_clash
    from validate import merged
    source=for_clash(source, merged())
    result={k:copy.deepcopy(v) for k,v in source.items() if k not in {'http','script-providers'}}
    result['mixed-port']=7890
    result['dns']['enable']=True
    result['proxy-providers']['机场']['path']='./providers/jimmy-airport.yaml'
    for name,p in result['rule-providers'].items():
        p.update(type='http',format='yaml',interval=86400,
                 path='./ruleset/jimmy-'+hashlib.sha256(name.encode()).hexdigest()[:12]+'.yaml')
    assert result['rules']==source['rules'] and result['proxy-groups']==source['proxy-groups']
    return result

def render():
    from build_ad_scripts import VERSION
    result=base_profile()
    remote_config=remote_profile(result)
    remote=('# Generated by tools/build_clash.py; full remotely updated Clash Verge profile.\n'
            f'# JIMMY-ROUTING {CLASH_ROUTING_VERSION}; curated AI and general pools; business selectors list groups.\n'
            f'# JIMMY-ADS {VERSION}; shared domain rules only, no MITM or scripts.\n'
            '# Import this URL as a remote profile; enable auto update, interval 1440 minutes.\n'
            '# Local profile Merge: private airport URL and personal settings only; no Jimmy routing snapshot.\n'
            '# See docs/CLASH-VERGE.md. Do not upload your merged private configuration.\n'
            +config_stamp(remote_config)
            +yaml.safe_dump(remote_config,allow_unicode=True,sort_keys=False,width=120))
    return {'config/clash-verge-auto.yaml':remote}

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
