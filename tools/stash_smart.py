"""Stash 5.1 adaptive groups. Only real provider entries can be smart members."""
import cat_pools
from urllib.parse import urlsplit
from airports import download_selector, STASH_DOWNLOAD_RULE, RULE_EXITS
from curated_pools import AI_REGIONS, AI_TOP12, MANUAL_CHECK_INTERVAL, name_filter


def apply_smart(config, cat):
    tiers = cat_pools.TIERS if cat else AI_REGIONS
    top = cat_pools.TOP if cat else AI_TOP12
    preferred = cat_pools.AI_MANUAL if cat else {}
    members = sum(tiers.values(), ())
    weights = (0.7, 1, 1.1, 1.2, 1.3) if cat else (0.7, 1, 1.2)
    priorities = [f'{name_filter(region, False)}:{weight}'
                  for region, weight in zip(tiers.values(), weights, strict=True)]
    groups = []
    for group in config['proxy-groups']:
        name = group['name']
        if name in tiers:
            continue
        if group['type'] == 'select' or (cat and name in (cat_pools.MANUAL_FIRST, cat_pools.FIXED)):
            groups.append(group)
            continue
        assert group['type'] == 'url-test' or name == top
        smart = dict(name=name, type='smart', hidden=True, use=['机场'], proxies=[])
        if name == top or name in preferred:
            pin = preferred.get(name, ())
            priority = [f'{name_filter(pin, False)}:0.25'] if pin else []
            smart['filter'] = name_filter(pin + members, False)
            smart['policy-priority'] = ';'.join(priority + priorities)
        else:
            smart['filter'] = group['filter'].replace('|^REJECT$', '').replace('|REJECT)$', ')$')
        groups.append(smart)
    # Keep a visible selector even on clients which collapse automatic groups.
    # The Smart child uses real provider entries only and never sweeps on idle.
    exits = RULE_EXITS['cat' if cat else 'ncloud']
    groups.extend([
        download_selector(),
        dict(name='下载优选', type='smart', hidden=True, use=['机场'],
             proxies=[], filter=name_filter(exits, False)),
    ])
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
