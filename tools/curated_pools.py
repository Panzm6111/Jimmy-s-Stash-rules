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
TIKTOK = ('美国 E', '美国 C', '美国 A', '美国 D', '新加坡 A', '美国 F', '美国 I', '日本 B')
MEMBERS = {'AI组': AI, '最优速组': NODE_FAST, 'TikTok': TIKTOK}
# The AI selector and fallback parent must never expand the airport themselves.
LEAF_MEMBERS = {**AI_REGIONS, '最优速组': NODE_FAST, 'TikTok': TIKTOK}
MANUAL_DEFAULT = '手动默认 · HKG A'
MANUAL_NODE = 'HKG A'
CHECK_INTERVAL = 3
CLASH_CHECK_INTERVAL = 60
STASH_CHECK_TIMEOUT = 3


def name_filter(names, reject=True):
    values = [*names, *(['REJECT'] if reject else [])]
    return '^(' + '|'.join(re.escape(n).replace(r'\ ', ' ') for n in values) + ')$'
