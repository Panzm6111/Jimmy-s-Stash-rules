"""Stash: order regions explicitly. Only compare latency inside one tier."""
from urllib.parse import urlsplit

import cat_pools
from airports import download_selector, STASH_DOWNLOAD_RULE, RULE_EXITS
from curated_pools import (AI_REGIONS, AI_TOP12, AI_TOLERANCE_MS, CHECK_INTERVAL,
                           MANUAL_CHECK_INTERVAL, NODE_FAST, POOL_TOLERANCE_MS, name_filter)


def ai_tiers(cat):
    # Reuse both airport manifests, splitting the last mixed-country tiers.
    if cat:
        tiers = dict(cat_pools.TIERS)
        malaysia, korea = tiers.pop('亚洲后备')
        return {**tiers, '马来西亚后备': (malaysia,), '韩国后备': (korea,)}
    germany, spain, uk = AI_REGIONS['欧洲后备']
    taiwan1, taiwan2, japan = AI_REGIONS['亚洲后备']
    return {'美国优先': AI_REGIONS['美国优先'], '德国后备': (germany,),
            '西班牙后备': (spain,), '英国后备': (uk,),
            '台湾后备': (taiwan1, taiwan2), '日本后备': (japan,)}


def speed_tiers(cat):
    # Preserve order of first appearance and keep every same-region backup.
    grouped = {}
    for node in (cat_pools.FAST if cat else NODE_FAST):
        region = node.split('|')[-1].split('-')[0].split()[0]
        region = {'HKG': '香港', '香港家宽': '香港', '日本原生': '日本'}.get(region, region)
        grouped.setdefault('优速 · ' + region, []).append(node)
    return grouped


def parent(name, children, interval=CHECK_INTERVAL, lazy=False):
    return dict(name=name, type='fallback', hidden=True, proxies=list(children),
                interval=interval, lazy=lazy, url='https://chatgpt.com/')


def leaf(name, members, *, ai=False, interval=CHECK_INTERVAL, lazy=False):
    # Stash appends provider entries AFTER explicit proxies. A leading REJECT
    # in a fallback would have priority. Use it only as a URLTest empty guard.
    return dict(name=name, type='url-test', hidden=True, proxies=['REJECT'],
                use=['机场'], filter=name_filter(members, False),
                interval=interval, lazy=lazy, url='https://chatgpt.com/',
                tolerance=AI_TOLERANCE_MS if ai else POOL_TOLERANCE_MS)


def apply_fallback(config, cat):
    top = cat_pools.TOP if cat else AI_TOP12
    source_tiers = cat_pools.TIERS if cat else AI_REGIONS
    preferred = cat_pools.AI_MANUAL if cat else {}
    tiers = ai_tiers(cat)
    fast = speed_tiers(cat)
    exits = RULE_EXITS['cat' if cat else 'ncloud']
    groups = []
    for group in config['proxy-groups']:
        name = group['name']
        if name in source_tiers:
            continue
        if name == top:
            groups.append(parent(top, tiers))
            groups.extend(leaf(k, v, ai=True) for k, v in tiers.items())
        elif name in preferred:
            first = '首选 · ' + name
            groups.append(parent(name, [first, top], MANUAL_CHECK_INTERVAL, lazy=True))
            groups.append(leaf(first, preferred[name], interval=MANUAL_CHECK_INTERVAL, lazy=True))
        elif name == '最优速组':
            groups.append(parent(name, fast, lazy=True))
            groups.extend(leaf(k, v, lazy=True) for k, v in fast.items())
        else:
            if group['type'] == 'url-test':
                group['lazy'] = True
                group['filter'] = group['filter'].replace('|^REJECT$', '').replace('|REJECT)$', ')$')
            groups.append(group)
    downloads = {'下载 · 日本': (exits[0],), '下载 · 美国': (exits[1],)}
    groups.extend([download_selector(), parent('下载优选', downloads, lazy=True)])
    groups.extend(leaf(k, v, lazy=True) for k, v in downloads.items())
    config['proxy-groups'] = groups
    # Stash routes tunnelled downloads by destination. Never rely on Mihomo's
    # provider.proxy or on a remote provider to route its own first request.
    hosts = {urlsplit(p['url']).hostname for section in ('rule-providers', 'script-providers')
             for p in config[section].values()}
    if hosts != {STASH_DOWNLOAD_RULE.split(',')[1]}:
        raise ValueError('Review Stash resource hosts before publishing')
    slot = next(i for i, r in enumerate(config['rules']) if r.startswith('RULE-SET,'))
    config['rules'].insert(slot, STASH_DOWNLOAD_RULE)
    # No separate timer sweeping every provider node in the background.
    config['proxy-providers']['机场']['health-check'].update(enable=False, interval=MANUAL_CHECK_INTERVAL)
