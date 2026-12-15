"""Evidence-selected airport names shared by both subscription formats."""
import re

# 2026-12-15: exact display names ranked by observed success, excluding Hong Kong.
AI = ('美国 A', '美国 B', '美国 C', '美国 E', '美国 D', '美国 H', '美国 G', '美国 I')
AI_TOP8 = 'AI top8'
AI_CHOICES = (AI_TOP8, '自动节点')
POOL_TOLERANCE_MS = 50
NODE_FAST = ('HKG M', 'HKG G', 'HKG J', 'HKG I', '美国 E', '美国 C', '美国 B', '日本 B')
TIKTOK = ('美国 E', '美国 C', '美国 A', '美国 D', '新加坡 A', '美国 F', '美国 I', '日本 B')
MEMBERS = {'AI组': AI, '最优速组': NODE_FAST, 'TikTok': TIKTOK}
# Only the default AI leaf is curated. The parent never expands a provider.
LEAF_MEMBERS = {AI_TOP8: AI, '最优速组': NODE_FAST, 'TikTok': TIKTOK}
MANUAL_DEFAULT = '手动默认 · HKG A'
MANUAL_NODE = 'HKG A'
CHECK_INTERVAL = 3
CLASH_CHECK_INTERVAL = 60
STASH_CHECK_TIMEOUT = 3


def name_filter(names, reject=True):
    values = [*names, *(['REJECT'] if reject else [])]
    return '^(' + '|'.join(re.escape(n).replace(r'\ ', ' ') for n in values) + ')$'
