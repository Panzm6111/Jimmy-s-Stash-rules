"""Regression checks for both editions, using only public rules and display names."""
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import cat_pools as cat
import curated_pools
from airports import PROFILES, CAT_STASH, NCLOUD_STASH, CAT_CLASH, NCLOUD_CLASH
from app_route_audit import decision
from stash_ai_guard import AI_RESOLVERS
from validate import load, provider_rules

CHANGED = ('🇹🇷|土耳其-IEPL 01', '🇹🇷|土耳其-IEPL 02', '🇰🇷|韩国家宽-中转 01', '🇰🇷|韩国家宽-中转 02',
           '🇯🇵|日本家宽-IEPL 01', '🇯🇵|日本家宽-IEPL 02', '🇹🇼|台湾家宽-IEPL 01', '🇹🇼|台湾家宽-IEPL 02',
           '🇭🇰|香港家宽-IEPL 02')
UNPROVEN = ('🇭🇰|香港家宽-中转 02', '🇻🇳|越南-IEPL 01', '🇩🇪|德国-IEPL 03', '🇺🇸|美国-家宽 02 5倍消耗',
            '🇺🇸|美国-家宽 01', '🇺🇸|美国-家宽 02', '🇯🇵|日本原生-直连 备用', '香港-IEPL 02', '新线路')
EXACT = ('aicode.clients.google.com', 'aicode.clients6.google.com', 'alkalicore-pa.clients.google.com',
         'alkalimakersuite-pa.clients.google.com', 'antigravity.static.usercontent.goog',
         'webchannel-alkalimakersuite-pa.clients.google.com')
SUFFIX = ('antigravity.google.com', 'openaifoundation.org', 'qwen.com', 'tabbit.ai',
          'undetectable.ai', 'appmiaoda.com', 'tabbit.com')


class SplitRules(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.profiles = {path: load(path) for path, _ in PROFILES}

    def test_non_airport_content_is_identical(self):
        for original, variant in [(NCLOUD_STASH, CAT_STASH), (NCLOUD_CLASH, CAT_CLASH)]:
            a, b = self.profiles[original], self.profiles[variant]
            self.assertEqual(set(a), set(b))
            for key in a.keys() - {'proxy-groups', 'proxy-providers'}:
                self.assertTrue(a[key] == b[key], (variant, key))
            left, right = [dict(c['proxy-providers']['机场']) for c in (a, b)]
            if variant == CAT_CLASH:
                self.assertNotEqual(left.pop('path'), right.pop('path'))
            self.assertEqual(left, right)
            self.assertEqual(left['url'], 'https://example.invalid/REPLACE_ON_DEVICE')
            defaults = lambda c: {g['name']: g['proxies'][0] for g in c['proxy-groups']
                                  if g['type'] == 'select' and g.get('proxies') and not g['name'].endswith('AI组')}
            self.assertEqual(defaults(a), defaults(b))

    def test_members_and_manual_boundaries(self):
        approved = sum(cat.REGIONS.values(), ())
        self.assertEqual(len(set(approved)), 90)
        self.assertEqual([len(v) for v in cat.REGIONS.values()], [58, 12, 12, 4, 2, 2])
        self.assertEqual(len(set(cat.FAST)), 7)
        self.assertIn('🇯🇵|日本原生-直连', cat.FAST)
        self.assertFalse(any('印度' in n for n in cat.FAST))
        self.assertIn('🇮🇳|印度-IEPL 01', cat.REGIONS['亚洲'])
        self.assertEqual(len(set(sum(cat.TIERS.values(), ()))), 7)
        self.assertEqual(sum(list(cat.TIERS.values())[1:-1], ()),
                         ('🇳🇴|挪威-IEPL 01', '🇬🇧|英国-IEPL 02', '🇳🇴|挪威-IEPL 02'))
        names = set(approved + CHANGED + UNPROVEN)
        for path, prefix in PROFILES:
            if path not in (CAT_STASH, CAT_CLASH):
                continue
            groups = {g['name'].removeprefix(prefix): g for g in self.profiles[path]['proxy-groups']}
            self.assertNotIn('稳定节点自动', groups)
            self.assertNotIn('其他地区', groups)
            self.assertNotIn('use', groups['总代理'])
            self.assertEqual(groups['总代理']['proxies'], [prefix+n for n in
                ('最优速组', 'AI组', *cat.SHORTCUTS, *cat.REGIONS, '自动节点', '手动节点')] + ['DIRECT', 'REJECT'])
            for key, choices in [('AI组', (cat.TOP, '自动节点')), ('TikTok', curated_pools.TIKTOK_CHOICES),
                                 (cat.TOP, cat.TIERS)]:
                self.assertEqual(groups[key]['type'], 'fallback' if key == cat.TOP else 'select')
                self.assertEqual(groups[key]['proxies'], [prefix+n for n in choices])
                self.assertNotIn('use', groups[key])
            for key in ('手动节点', '自动节点'):
                regex = re.compile(groups[key]['filter'])
                self.assertTrue(all(regex.search(n) for n in names))
                self.assertFalse(any(regex.search(n) for n in ('套餐到期: 2030', '距离下次重置: 5天', '剩余流量: 10 GB')))
                self.assertEqual(groups[key]['use'], ['机场'])
            pools = {**cat.TIERS, **cat.SHORTCUTS, **cat.REGIONS, '最优速组': cat.FAST}
            for key, expected in pools.items():
                g = groups[key]
                self.assertEqual(g['type'], 'url-test')
                self.assertEqual(g['tolerance'], 200 if key in cat.TIERS else 50)
                self.assertEqual(g['use'], ['机场'])
                self.assertNotIn('include-all', g)
                self.assertEqual(g['empty-fallback'] if prefix else g['proxies'][0], 'REJECT')
                regex = re.compile(g['filter'])
                self.assertEqual({n for n in names if regex.search(n)}, set(expected), key)
                self.assertFalse(set(expected) - set(approved))

    def test_ai_inline_and_paired_dns_without_remote_domains(self):
        for path, prefix in PROFILES:
            cfg = self.profiles[path]
            # Remove the four remote AI domain lists without modifying the on-disk snapshots.
            sets = provider_rules(cfg)
            for source in ('海外AI', '海外AI补充', '国内AI', 'Apple智能'):
                sets[source] = []
            dns = cfg['dns']['nameserver-policy']
            resolvers = [url + ('#Jimmy · AI组' if prefix else '') for url in AI_RESOLVERS]
            for host in EXACT + SUFFIX:
                suffix = host in SUFFIX
                self.assertEqual(dns[('+.' if suffix else '') + host], resolvers)
                for sample in (host, 'fixture.'+host) if suffix else (host,):
                    self.assertEqual(decision(cfg, sets, sample)[:2], (prefix+'AI组', 'inline'), sample)
                if not suffix:
                    self.assertNotIn('+.'+host, dns)
            for domain in ('+.clients.google.com', '+.clients6.google.com', '+.usercontent.goog'):
                self.assertNotIn(domain, dns)

    def test_ads_and_controls(self):
        for path, prefix in PROFILES:
            cfg = self.profiles[path]
            sets = provider_rules(cfg)
            for h in ('ads-img-bak.xhscdn.com', 'canvas-cdn.gdt.qq.com', 'p9-ad-sign.byteimg.com'):
                self.assertEqual(decision(cfg, sets, h)[:2], (prefix+'广告拦截', 'App广告域名'))
            for h in ('image.xhscdn.com', 'qpic.cn', 'p9-sign.byteimg.com', 'p0.meituan.net', 'push2.eastmoney.com'):
                self.assertEqual(decision(cfg, sets, h)[0], 'DIRECT')
            # Track divergent upstream behavior. An observed block alone is not an app failure.
            for h in ('im-x.jd.com', 'gw.im.weibo.cn', 'gw1.im.weibo.cn', 'dns.jd.com',
                      'maplocatesdksnapshot.d.meituan.net'):
                self.assertEqual(decision(cfg, sets, h)[0], 'DIRECT' if prefix else '广告拦截', h)
