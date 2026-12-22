"""Publish both client formats for each supported airport."""
NCLOUD_STASH = 'config/stash.yaml'
NCLOUD_CLASH = 'config/clash-verge-auto.yaml'
CAT_STASH = 'config/stash-cat.yaml'
CAT_CLASH = 'config/clash-verge-cat.yaml'
RULE_DOWNLOAD = '规则下载'
STASH_DOWNLOAD_RULE = 'DOMAIN,raw.githubusercontent.com,' + RULE_DOWNLOAD
# Keep both clients on the same tested exits for each airport.
RULE_EXITS = {
    'cat': ('🇯🇵|日本原生-IEPL 02', '🇺🇸|美国-IEPL 02'),
    'ncloud': ('日本 B', '美国 E'),
}
BUSINESS_DEFAULTS = {
    '总代理': 'AI组', 'TikTok': '日本', 'Netflix': '美国', 'YouTube': '美国',
    'Telegram': '自动节点', 'Apple': 'DIRECT', 'Microsoft': 'DIRECT',
    '未匹配流量': 'AI组', '国内直连': 'DIRECT', '广告拦截': 'REJECT', 'Adobe': 'DIRECT',
}


def download_selector():
    return dict(name=RULE_DOWNLOAD, type='select', hidden=False,
                proxies=['下载优选', 'DIRECT', '自动节点', '手动节点'])


def align_business(groups):
    """Common business choices. Never use one airport's pins in the other."""
    for group in groups:
        name = group['name']
        if name not in BUSINESS_DEFAULTS:
            continue
        choices = group['proxies']
        if name == '总代理':
            for key in ('use', 'filter'):
                group.pop(key, None)
            order = ('AI组', '最优速组', '美国', '日本', '韩国', '香港', '台湾', '新加坡',
                     '亚洲', '欧洲', '北美', '南美', '大洋洲', '非洲', '其他地区',
                     '自动节点', '手动节点', 'DIRECT', 'REJECT')
            choices.sort(key=order.index)
        if '其他地区' in choices and '欧洲' not in choices:
            choices.insert(choices.index('其他地区'), '欧洲')
        first = BUSINESS_DEFAULTS[name]
        choices.insert(0, choices.pop(choices.index(first)))
    return groups
PROFILES = ((NCLOUD_STASH, ''), (NCLOUD_CLASH, ''),
            (CAT_STASH, ''), (CAT_CLASH, ''))
