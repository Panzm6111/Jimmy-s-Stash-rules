"""Cat Rules: reviewed display names only. Never load private provider data here."""
from copy import deepcopy
from curated_pools import AI_REGIONS, AI_TOP12, MANUAL_CHECK_INTERVAL, name_filter

TOP = 'AI Top7'
# Use one fallback slot per European line. Airport list order can change.
TIERS = {
    '美国优先': ('🇺🇸|美国-IEPL 02', '🇺🇸|美国-进阶IEPL 02'),
    '挪威首选': ('🇳🇴|挪威-IEPL 01',),
    '英国后备': ('🇬🇧|英国-IEPL 02',),
    '挪威后备': ('🇳🇴|挪威-IEPL 02',),
    '日本后备': ('🇯🇵|日本原生-IEPL 01', '🇯🇵|日本原生-IEPL 02'),
}
FAST = (
    '🇭🇰|香港-IEPL 02', '🇹🇼|台湾-IEPL 02', '🇲🇾|马来西亚-IEPL 02',
    '🇰🇷|韩国家宽-IEPL 03', '🇲🇾|马来西亚-IEPL 01', '🇯🇵|日本原生-IEPL 02', '🇹🇼|台湾-进阶IEPL 02',
)


# Visible selector labels differ from the airport's full names. Resolve only
# the exact live provider member, never the DIRECT policy or a similar exit.
AI_MANUAL = {n.split('|', 1)[1]: (n,) for n in (
    '🇯🇵|日本原生-直连', '🇰🇷|韩国家宽-IEPL 03', '🇹🇼|台湾-IEPL 02',
)}
AI_CHOICES = (TOP, '自动节点', *AI_MANUAL)
MANUAL_EXIT = '🇺🇸|美国-IEPL 01'
MANUAL_FIRST = MANUAL_EXIT.split('|')[1]
DEFAULTS = {
    '总代理': 'AI组', '手动节点': MANUAL_FIRST, 'AI组': TOP, 'TikTok': '日本',
    'Netflix': '美国', 'YouTube': '美国', 'Telegram': '自动节点', 'Apple': 'DIRECT',
    'Microsoft': 'DIRECT', '未匹配流量': 'AI组', '国内直连': 'DIRECT',
    '广告拦截': 'REJECT', 'Adobe': 'DIRECT',
}


def numbered(base, count=2):
    return tuple(f'{base} {i:02}' for i in range(1, count + 1))


def standard(base, advanced):
    return (*numbered(base + '-IEPL', 3), *numbered(base + '-中转'),
            base + '-直连', *numbered(base + '-进阶IEPL', advanced))


def pairs(*bases):
    return tuple(line for base in bases for line in numbered(base + '-IEPL'))


SHORTCUTS = {
    '美国': (*pairs('🇺🇸|美国'), *numbered('🇺🇸|美国-中转'), '🇺🇸|美国-家宽 01 5倍消耗',
           '🇺🇸|美国-直连', *numbered('🇺🇸|美国-进阶IEPL'), *numbered('🇺🇸|美国-进阶中转')),
    '日本': (*pairs('🇯🇵|日本', '🇯🇵|日本原生'), *numbered('🇯🇵|日本-中转'),
           *numbered('🇯🇵|日本原生-中转'), '🇯🇵|日本原生-直连'),
    '韩国': numbered('🇰🇷|韩国家宽-IEPL', 3),
    '香港': (*standard('🇭🇰|香港', 3), '🇭🇰|香港家宽-IEPL 01', '🇭🇰|香港家宽-中转 01', '🇭🇰|香港家宽-直连'),
    '台湾': standard('🇹🇼|台湾', 2),
    '新加坡': standard('🇸🇬|新加坡', 4),
}
REGIONS = {
    '亚洲': (*SHORTCUTS['日本'], *SHORTCUTS['韩国'], *SHORTCUTS['香港'], *SHORTCUTS['台湾'],
           *SHORTCUTS['新加坡'], '🇲🇴|澳门-IEPL', '🇻🇳|越南-IEPL 02',
           *pairs('🇮🇩|印度尼西亚', '🇮🇳|印度', '🇵🇭|菲律宾', '🇹🇭|泰国', '🇲🇾|马来西亚', '🇦🇪|阿联酋', '🇻🇳|越南家宽')),
    '欧洲': pairs('🇳🇴|挪威', '🇬🇧|英国', '🇩🇪|德国', '🇫🇷|法国', '🇮🇹|意大利', '🇺🇦|乌克兰'),
    '北美': (*SHORTCUTS['美国'], *pairs('🇨🇦|加拿大')),
    '南美': pairs('🇧🇷|巴西', '🇦🇷|阿根廷'),
    '大洋洲': numbered('🇦🇺|澳洲 IEPL'),
    '非洲': pairs('🇳🇬|尼日利亚'),
}


def groups(source):
    """Apply Cat-specific choices and initial selections without touching NCloud."""
    base = {g['name']: deepcopy(g) for g in source}
    general = dict(base['总代理'], proxies=['最优速组', 'AI组', *SHORTCUTS, *REGIONS,
                                          '自动节点', '手动节点', 'DIRECT', 'REJECT'])
    for key in ('use', 'filter'):
        general.pop(key, None)
    # A provider is populated after profile parsing. Use one exact, fail-closed
    # member first, then let the provider supply the remaining manual choices.
    manual = dict(base['手动节点'], proxies=[MANUAL_FIRST])
    manual['exclude-filter'] = name_filter([MANUAL_EXIT], reject=False)
    result = [general, manual, base['自动节点'],
              dict(base['AI组'], proxies=list(AI_CHOICES)),
              dict(base[AI_TOP12], name=TOP, proxies=list(TIERS)),
              dict(base['日本'], name=MANUAL_FIRST, hidden=True, interval=MANUAL_CHECK_INTERVAL, filter=name_filter([MANUAL_EXIT]))]
    for name, members in AI_MANUAL.items():
        result.append(dict(base['美国优先'], name=name, hidden=True, interval=MANUAL_CHECK_INTERVAL,
                           filter=name_filter(members)))
    for name, members in {**TIERS, '最优速组': FAST, **SHORTCUTS, **REGIONS}.items():
        prototype = '美国优先' if name in TIERS else '最优速组' if name == '最优速组' else '日本'
        result.append(dict(base[prototype], name=name, filter=name_filter(members)))
    replaced = {g['name'] for g in result} | {AI_TOP12, *AI_REGIONS, '其他地区'}
    for name, group in base.items():
        if name in replaced:
            continue
        choices = group.get('proxies', [])
        if '其他地区' in choices:
            index = choices.index('其他地区')
            choices[index:index + 1] = [n for n in ('韩国', *REGIONS) if n not in choices]
        result.append(group)
    for group in result:
        if group['type'] == 'select':
            first = DEFAULTS[group['name']]
            choices = group['proxies']
            choices.insert(0, choices.pop(choices.index(first)))
    return result
