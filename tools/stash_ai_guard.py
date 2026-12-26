"""Shared AI routing with client-specific resolver and health-check options.

Native semantics: https://stash.wiki/features/dns-server (iOS 3.6+).
Keep this out of Mihomo: follow-rule is a Stash option, not respect-rules.
"""
import copy
import ipaddress
from airports import STASH_DOWNLOAD_RULE, align_business
from curated_pools import tolerance_ms, STASH_CHECK_TIMEOUT
from provider_sources import ai_snapshot_routes

# Keep the reviewed realtime relays next to the first-party domains, ahead of
# remote providers. Never extend this to all of livekit.cloud or all UDP.
AI_SUFFIXES = ('chatgpt.com', 'openai.com', 'oaistatic.com', 'oaiusercontent.com',
               'chatgpt.livekit.cloud', 'turn.livekit.cloud', 'host.livekit.cloud')
AI_RESOLVERS = ('https://1.1.1.1/dns-query', 'https://8.8.8.8/dns-query')
BOOTSTRAP = ('https://223.5.5.5/dns-query', 'https://1.12.12.12/dns-query')
DNS_ROUTES = (
    'IP-CIDR,1.1.1.1/32,AI组,no-resolve',
    'IP-CIDR,8.8.8.8/32,AI组,no-resolve',
    'DOMAIN,dns.alidns.com,DIRECT',
    'DOMAIN,doh.pub,DIRECT',
)
# Keep known Muse hosts on the AI policy and its DNS before providers load.
# The wider shared domains follow the ad layer but precede social providers.
MUSE_SUFFIXES = ('meta.ai', 'muse.ai', 'metaaivm.com', 'metaaiusercontent.com', 'xx.fbcdn.net')
MUSE_HOSTS = ('ar.graph.meta.com', 'www.meta.com', 'graph.facebook.com', 'www.facebook.com',
              'accountscenter.instagram.com', 'graph.instagram.com')
META_SHARED = ('meta.com', 'facebook.com', 'facebook.net', 'fbcdn.net', 'fbsbx.com', 'fb.com')
# Only audited mainland service domains bypass AI. Never switch a shared parent
# (e.g. tencent.com, aliyun.com) or infer the destination from the app label.
CN_AI_SUFFIXES = (
    'doubao.com', 'doubaoapps.com', 'doubaocdn.com', 'doubao-dev.com',
    'qianwen.com', 'qianwenai.com', 'tongyi.com', 'qianwen.aliyun.com', 'tongyi.aliyun.com',
    'kimi.com', 'moonshot.cn', 'yuanbao.tencent.com', 'hunyuan.tencent.com', 'yuanqi.tencent.com',
    'deepseek.com', 'deepseeksvc.com', 'wenxin.baidu.com', 'yiyan.baidu.com',
    'xinghuo.xfyun.cn', 'zhipuai.cn', 'bigmodel.cn', 'chatglm.cn', 'coze.cn', 'metaso.cn',
)
CN_AI_ROUTES = tuple('DOMAIN-SUFFIX,' + h + ',DIRECT' for h in CN_AI_SUFFIXES)


def domestic_ai(host):
    return any(host == h or host.endswith('.' + h) for h in CN_AI_SUFFIXES)


# Route app and extension requests identically without relying on a process
# name. Do not match all of googleapis.com, Cloudflare, Apple or UDP traffic.
APP_SUFFIXES = ('chub.ai', 'charhub.io', 'wyvern.chat', 'sillytavern.app', 'sillytavern.wiki',
                'aicharactercards.com', 'parallel.ai')
APP_AUTH = ('openai-api.arkoselabs.com', 'api.revenuecat.com', 'oauthaccountmanager.googleapis.com',
            'identitytoolkit.googleapis.com', 'securetoken.googleapis.com')
RTC_HOSTS = ('stun.cloudflare.com', 'turn.cloudflare.com', 'stun.l.google.com',
             'stun1.l.google.com', 'stun2.l.google.com', 'stun3.l.google.com', 'stun4.l.google.com')
CORE_ROUTES = (tuple('DOMAIN-SUFFIX,' + h + ',AI组' for h in AI_SUFFIXES + MUSE_SUFFIXES + APP_SUFFIXES)
               + tuple('DOMAIN,' + h + ',AI组' for h in MUSE_HOSTS + APP_AUTH + RTC_HOSTS + ('desktopcommander.app', 'aihorde.net')))
TIKTOK_ENTRY_HOSTS = ('www.tiktok.com', 'api16-normal-c-useast1a.tiktokv.com',
                     'api16-normal-c-alisg.tiktokv.com', 'v16.tiktokcdn.com')
TIKTOK_ROUTES = tuple('DOMAIN,' + host + ',TikTok' for host in TIKTOK_ENTRY_HOSTS)
STASH_ONLY_ROUTES = (*DNS_ROUTES, STASH_DOWNLOAD_RULE)


def paired_ai_dns_policy(rules, resolvers, domestic):
    """Bind each AI domain and subscribed domain collection to the AI resolvers."""
    local = list(domestic)
    policy = {'+.' + h: local for h in CN_AI_SUFFIXES}
    servers = list(resolvers)
    prefixes = {'DOMAIN': '', 'DOMAIN-SUFFIX': '+.', 'RULE-SET': 'rule-set:'}
    for rule in rules:
        fields = rule.split(',')
        if len(fields) == 3 and fields[2] == 'AI组' and fields[0] in prefixes:
            key = prefixes[fields[0]] + fields[1]
            policy.setdefault(key, servers)
    return policy


def is_lan_exception(rule):
    """Recognize the local suffixes and private/link-local network rules in the template."""
    if rule in ('DOMAIN-SUFFIX,local,DIRECT', 'DOMAIN-SUFFIX,lan,DIRECT', 'DOMAIN,localhost,DIRECT'):
        return True
    fields = rule.split(',')
    if fields[0] not in ('IP-CIDR', 'IP-CIDR6') or fields[2:] != ['DIRECT', 'no-resolve']:
        return False
    network = ipaddress.ip_network(fields[1])
    return network.is_private or (network.version == 4 and network.subnet_of(ipaddress.ip_network('100.64.0.0/10')))


def prioritize_ai_rules(rules):
    """Keep AI traffic on its selected pool even for shared login or CDN domains."""
    ai_rules = dict.fromkeys(CORE_ROUTES)
    local_rules = []
    other_rules = []
    for rule in rules:
        parts = rule.split(',')
        if parts[0] in ('DOMAIN', 'DOMAIN-SUFFIX') and parts[2] == 'AI组' and domestic_ai(parts[1]):
            continue
        if is_lan_exception(rule):
            local_rules.append(rule)
        elif rule.split(',')[2:3] == ['AI组']:
            ai_rules[rule] = None
        else:
            other_rules.append(rule)
    return [*local_rules, *CN_AI_ROUTES, *ai_rules, *other_rules]


def apply(source):
    config = copy.deepcopy(source)
    dns = config['dns']
    # A separate direct, encrypted node resolver prevents DNS -> proxy -> DNS
    # recursion when the private airport uses domain names for server addresses.
    dns.update({'follow-rule': True, 'default-nameserver': list(BOOTSTRAP),
                'proxy-server-nameserver': list(BOOTSTRAP)})
    # Some AI login hosts also occur in direct and general-purpose rules.
    # Evaluate the dedicated domains and all live AI providers first.
    config['rules'].extend(ai_snapshot_routes(config))
    config['rules'] = prioritize_ai_rules(config['rules'])
    slot = config['rules'].index('RULE-SET,基础广告,广告拦截') + 1
    config['rules'][slot:slot] = ['DOMAIN-SUFFIX,' + host + ',AI组' for host in META_SHARED]
    dns['nameserver-policy'] = paired_ai_dns_policy(config['rules'], AI_RESOLVERS, dns['nameserver'])
    if not any(key.startswith('rule-set:') for key in dns['nameserver-policy']):
        raise ValueError('AI DNS guard requires the maintained AI rule providers')
    moved = set(TIKTOK_ROUTES) | set(DNS_ROUTES)
    config['rules'] = [*DNS_ROUTES, *(r for r in config['rules'] if r not in moved)]
    slot = config['rules'].index('RULE-SET,TikTok广告,广告拦截') + 1
    config['rules'][slot:slot] = TIKTOK_ROUTES
    for group in config['proxy-groups']:
        if group['type'] == 'url-test':
            group['tolerance'] = tolerance_ms(group['name'])
        if group['type'] in {'url-test','fallback'}:
            # Stash shares each node's health among groups. A single target
            # prevents generic 204 probes overwriting an AI transport failure.
            group['url'] = 'https://chatgpt.com/'
    for provider in config['proxy-providers'].values():
        provider.update({'benchmark-url':'https://chatgpt.com/','benchmark-timeout':STASH_CHECK_TIMEOUT})
        provider.setdefault('health-check',{}).update(enable=True,url='https://chatgpt.com/')
    return config


def for_clash(source, baseline):
    """Retain the established Clash DNS/groups; do not copy Stash-only options."""
    config = copy.deepcopy(source)
    config['dns'] = copy.deepcopy(baseline['dns'])
    config['proxy-groups'] = align_business(copy.deepcopy(baseline['proxy-groups']))
    for provider in config.get('proxy-providers',{}).values():
        provider.pop('benchmark-url',None)
        provider.pop('benchmark-timeout',None)
    config['rules'] = [r for r in config['rules'] if r not in STASH_ONLY_ROUTES]
    return config
