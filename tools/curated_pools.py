"""Evidence-selected airport names shared by both subscription formats."""
import re

# 2026-12-16: reviewed failover order. Only each region's members compete on latency.
AI_TOP12 = 'AI Top12'
AI_CHOICES = (AI_TOP12, '自动节点')
AI_REGIONS = {
    '美国优先': ('美国 A', '美国 B', '美国 C', '美国 E', '美国 H', '美国 I'),
    '欧洲后备': ('德国', '西班牙', '英国 B'),
    '亚洲后备': ('台湾 B', '台湾 D', '日本 A'),
}
AI = tuple(name for members in AI_REGIONS.values() for name in members)
POOL_TOLERANCE_MS = 50
NODE_FAST = ('HKG M', 'HKG G', 'HKG J', 'HKG I', '美国 E', '美国 C', '美国 B', '日本 B')
TIKTOK_CHOICES = ('AI组', '自动节点', '日本', '台湾', '香港', '新加坡', '欧洲')
MEMBERS = {'AI组': AI, '最优速组': NODE_FAST}
LEAF_MEMBERS = {**AI_REGIONS, '最优速组': NODE_FAST}
AI_TOLERANCE_MS = 200


def tolerance_ms(name):
    from cat_pools import TIERS
    return AI_TOLERANCE_MS if name in AI_REGIONS or name in TIERS else POOL_TOLERANCE_MS


CHECK_INTERVAL = 180
CLASH_CHECK_INTERVAL = CHECK_INTERVAL
MANUAL_CHECK_INTERVAL = 1200
STASH_CHECK_TIMEOUT = 3


def name_filter(names, reject=True):
    values = [*names, *(['REJECT'] if reject else [])]
    return '^(' + '|'.join(re.escape(n).replace(r'\ ', ' ') for n in values) + ')$'
