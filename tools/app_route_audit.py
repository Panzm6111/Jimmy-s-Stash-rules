"""Representative public app/comment routing guards, not authenticated app tests."""
import hashlib
import ipaddress
import json
import re
from pathlib import Path
from urllib.parse import urlsplit
from airports import PROFILES
import yaml
from validate import ROOT, provider_rules, matches
from provider_sources import domestic_fallbacks, tiktok_douyin_overlap


def decision(config,sets,host,address=""):
    for rule in config['rules']:
        fields=rule.split(',')
        if fields[0]=='RULE-SET':
            for item in sets[fields[1]]:
                if matches(item,host,address):return fields[2],fields[1],item
        elif fields[0] in {'DOMAIN','DOMAIN-SUFFIX','DOMAIN-KEYWORD','IP-CIDR','IP-CIDR6'}:
            if matches(','.join(fields[:2]),host,address):return fields[2],'inline',','.join(fields[:2])
        elif fields[0]=='MATCH':return fields[1],'MATCH',''
    raise ValueError('missing terminal route')


def audit(config,sets,cases,prefix=''):
    # A DIRECT route says nothing about Stash decrypting the host or rewriting
    # a particular path. Keep the two checks separate, including in receipts.
    mitm = set(config.get('http', {}).get('mitm', []))
    results=[]
    for case in cases:
        host=urlsplit(case['url']).hostname
        policy,provider,matched=decision(config,sets,host)
        expected=case['policy'] if case['policy'] in {'DIRECT','REJECT'} else prefix+case['policy']
        handlers=[]
        if case.get('unmodified_http'):
            for item in config.get('http',{}).get('url-rewrite',[]):
                if re.search(item.rsplit(' - ',1)[0],case['url']):handlers.append('rewrite')
            for item in config.get('http',{}).get('script',[]):
                if re.search(item['match'],case['url']):handlers.append(item['name'])
        expected_mitm = case.get('stash_mitm') if 'http' in config else False
        mitm_ok = expected_mitm is None or (host in mitm) == expected_mitm
        results.append(dict(app=case['app'],surface=case['surface'],host=host,expected=expected,
                            actual=policy,provider=provider,matched_rule=matched,
                            mitm=host in mitm,expected_mitm=expected_mitm,
                            http_handlers=handlers,ok=policy==expected and not handlers and mitm_ok))
    return results


def audit_domestic_protection(config, sets):
    """Detect withdrawn upstream coverage even when the inline copy still wins."""
    failures = []
    checks = 0
    rules = config['rules']
    low = rules.index('RULE-SET,东方财富直连,DIRECT')
    high = next(i for i, r in enumerate(rules) if r.startswith('RULE-SET,基础广告,'))
    inline = set(rules[low + 1:high])
    # Only these explicit HTTP modules currently overlap protected app hosts.
    # Banking, login and payment hosts must never inherit their MITM scope.
    app_mitm = {'api.m.jd.com', 'api.weibo.cn', 'mp.weixin.qq.com', 'edith.xiaohongshu.com'}
    mitm = set(config.get('http', {}).get('mitm', [])) - app_mitm
    for source, entries in domestic_fallbacks().items():
        live = set(sets[source])
        absent = {**sets, source: []}
        for entry in entries:
            kind, value = entry.split(',')
            labels = value.split('.')
            covered = entry in live or (kind == 'DOMAIN' and any(
                'DOMAIN-SUFFIX,' + '.'.join(labels[i:]) in live for i in range(len(labels))))
            if not covered:
                failures.append(dict(source=source, rule=entry, error='upstream coverage withdrawn'))
            if entry + ',DIRECT' not in inline:
                failures.append(dict(source=source, rule=entry, error='missing or misplaced inline rule'))
            if any(matches(entry, host) for host in mitm):
                failures.append(dict(source=source, rule=entry, error='unexpected MITM'))
            hosts = [value, 'fixture.' + value] if kind == 'DOMAIN-SUFFIX' else [value]
            for host in hosts:
                checks += 1
                policy, provider, _ = decision(config, absent, host)
                if policy != 'DIRECT':
                    failures.append(dict(source=source, host=host, error='single source missing',
                                         actual=policy, provider=provider))
    return dict(ok=not failures, checks=checks, failures=failures)


def audit_ai_sources(config, sets, prefix):
    """Exercise every maintained AI host and suffix, and each published voice IP."""
    from stash_ai_guard import domestic_ai
    providers = ('海外AI', '海外AI补充', '国内AI', 'Apple智能', 'OpenAI语音')
    samples = set()
    failures = []
    for name in providers:
        if not sets.get(name):
            failures.append({'provider': name, 'error': 'missing or empty provider'})
        for rule in sets.get(name, []):
            kind, value, *_ = rule.split(',')
            if kind in ('DOMAIN', 'DOMAIN-SUFFIX'):
                samples.add((value, ''))
                if kind == 'DOMAIN-SUFFIX':
                    samples.add(('fixture.' + value, ''))
            elif kind == 'DOMAIN-KEYWORD':
                samples.add(('fixture-' + value + '.example', ''))
            elif kind in ('IP-CIDR', 'IP-CIDR6'):
                samples.add(('', str(ipaddress.ip_network(value).network_address)))
            else:
                failures.append({'provider': name, 'rule': rule, 'error': 'unsupported AI rule'})
    for host, address in sorted(samples):
        target = 'DIRECT' if domestic_ai(host) else prefix + 'AI组'
        actual, provider, rule = decision(config, sets, host, address)
        if actual != target:
            failures.append({'destination': host or address, 'actual': actual, 'provider': provider, 'rule': rule})
    return {'ok': not failures, 'destinations': len(samples), 'failures': failures}


def audit_profiles(root=ROOT,live_sources=None):
    root=Path(root);cases=json.loads((root/'tests/fixtures/app-routes.json').read_text(encoding='utf-8'))['cases']
    by_url={x['url']:x for x in live_sources or []};profiles=[]
    for filename,prefix in PROFILES:
        config=yaml.safe_load((root/filename).read_text(encoding='utf-8'));sets=provider_rules(config)
        if live_sources is not None:
            from verify_subscriptions import parsed_rules
            for name,provider in config['rule-providers'].items():
                item=by_url.get(provider['url'])
                if item:
                    raw=(root/item['cached_file']).read_bytes()
                    if hashlib.sha256(raw).hexdigest()!=item['sha256']:raise ValueError('checked source changed')
                    sets[name]=parsed_rules(raw,provider['behavior'])
                elif 'raw.githubusercontent.com/Panzm6111/' not in provider['url']:
                    raise ValueError('missing checked source')
        results=audit(config,sets,cases,prefix)
        # Client-side direct subscriptions can drift before a reviewed snapshot
        # is refreshed. Also flag a removed overlap even if the later rule happens
        # to route the sample to TikTok today.
        left=config['rules'].index('RULE-SET,小红书直连,DIRECT') + 1
        right=config['rules'].index('RULE-SET,抖音直连,DIRECT')
        actual=config['rules'][left:right]
        overlap=tiktok_douyin_overlap(sets['TikTok'],sets['抖音直连']+sets['抖音补充'])
        expected=[rule+','+prefix+'TikTok' for rule in overlap]
        profiles.append({'profile':filename,'results':results,'ai_sources':audit_ai_sources(config,sets,prefix),
                         'domestic_protection':audit_domestic_protection(config,sets),
                         'tiktok_douyin_overlap':{'ok':actual==expected,'expected':expected,'actual':actual}})
    flat=[x for profile in profiles for x in profile['results']]
    return {'ok':all(x['ok'] for x in flat) and all(p['tiktok_douyin_overlap']['ok'] and p['ai_sources']['ok']
                                                   and p['domestic_protection']['ok'] for p in profiles),
            'passed':sum(x['ok'] for x in flat),
            'failed':sum(not x['ok'] for x in flat),'profiles':profiles,
            'boundary':'Public host/path samples; no app login, comment loading, posting, IP display or iPhone acceptance.'}


if __name__=='__main__':
    result=audit_profiles()
    print(json.dumps(result,ensure_ascii=False,indent=2))
    raise SystemExit(0 if result['ok'] else 1)
