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
EXACT = ('aihorde.net', 'openai-api.arkoselabs.com', 'aicode.clients.google.com', 'aicode.clients6.google.com', 'alkalicore-pa.clients.google.com',
         'alkalimakersuite-pa.clients.google.com', 'antigravity.static.usercontent.goog',
         'webchannel-alkalimakersuite-pa.clients.google.com')
SUFFIX = ('antigravity.google.com', 'openaifoundation.org', 'qwen.com', 'tabbit.ai',
          'undetectable.ai', 'appmiaoda.com', 'tabbit.com')


class SplitRules(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.profiles = {path: load(path) for path, _ in PROFILES}

    def test_pool_periods_and_domestic_fallbacks(self):
        for path, cfg in self.profiles.items():
            groups = {g['name']: g for g in cfg['proxy-groups']}
            is_cat = path in (CAT_STASH, CAT_CLASH)
            top = cat.TOP if is_cat else curated_pools.AI_TOP12
            if path in (CAT_CLASH, NCLOUD_CLASH):
                for name in (top, *groups[top]['proxies'], '最优速组'):
                    self.assertEqual(groups[name]['interval'], 180, (path, name))
                    self.assertEqual(groups[name]['max-failed-times'], 1)
                self.assertEqual(groups['最优速组']['tolerance'], 50)
                if is_cat:
                    for name in cat.AI_MANUAL:
                        for key in (name, '首选 · ' + name):
                            self.assertEqual(groups[key]['interval'], 1200)
                            self.assertEqual(groups[key]['max-failed-times'], 1)
            else:
                self.assertFalse(cfg['proxy-providers']['机场']['health-check']['enable'])
                for group in groups.values():
                    if group['type'] == 'select':
                        continue
                    if is_cat and group['name'] in (cat.MANUAL_FIRST, cat.FIXED):
                        self.assertEqual(group['interval'], 1200)
                        continue
                    self.assertNotIn('policy-priority', group)
                    if group['type'] == 'fallback':
                        self.assertTrue(group['proxies'])
                        self.assertFalse(set(group) & {'use','filter','tolerance'})
                        self.assertTrue(set(group['proxies']) <= groups.keys())
                    else:
                        self.assertEqual(group['type'], 'url-test')
                        self.assertEqual(group['proxies'], ['REJECT'])
                        self.assertEqual(group['use'], ['机场'])
                    self.assertEqual(group['url'],'https://chatgpt.com/')
                for name in [top,*groups[top]['proxies']]:
                    self.assertEqual(groups[name]['interval'],180)
                    self.assertFalse(groups[name]['lazy'])
            self.assertFalse(any(0 < g.get('interval', 0) < 180 for g in groups.values()))
            self.assertEqual(cfg['proxy-providers']['机场']['interval'], 86400)
            for label in ('国内服务', '通用代理'):
                provider = cfg['rule-providers'][label]
                self.assertEqual((provider['behavior'], provider['format']), ('domain', 'yaml'))
                self.assertTrue(provider['url'].endswith('.yaml'))
                if 'path' in provider:
                    self.assertTrue(provider['path'].endswith('.yaml'))
            for host in ('www.jd.com', 'www.taobao.com', 'www.bilibili.com'):
                self.assertLess(cfg['rules'].index('DOMAIN,'+host+',DIRECT'),
                                cfg['rules'].index('RULE-SET,国内服务,DIRECT'))

    def test_display_names_and_references(self):
        for path, cfg in self.profiles.items():
            groups = cfg['proxy-groups']
            names = {g['name'] for g in groups}
            self.assertEqual(len(groups), len(names))
            targets = names | {'DIRECT', 'REJECT', 'REJECT-DROP', 'PASS'}
            for g in groups:
                self.assertTrue(g.get('use') or g.get('proxies') or g.get('include-all'))
                self.assertFalse(set(g.get('proxies', [])) - targets)
                self.assertFalse(set(g.get('use', [])) - cfg['proxy-providers'].keys())
            for kind in ('script-providers', 'rule-providers', 'proxy-providers'):
                for label, provider in cfg.get(kind, {}).items():
                    self.assertTrue(label.strip() and 'jimmy' not in label.lower())
                    if 'proxy' in provider:
                        self.assertIn(provider['proxy'], targets)
            for rule in cfg['rules']:
                fields = rule.split(',')
                self.assertIn(fields[1 if fields[0] == 'MATCH' else 2], targets)
            self.assertEqual({s['name'] for s in cfg.get('http', {}).get('script', [])},
                             set(cfg.get('script-providers', {})))
            text = (ROOT / path).read_text(encoding='utf8')
            visible = text.replace('Jimmy-s-Stash-rules', '').replace('/jimmy-stash-check', '')
            self.assertNotIn('jimmy', visible.lower())
            self.assertTrue(all(n.strip() and n == n.strip(' ·') for n in names))

    def test_only_top_as_secondary_for_pins(self):
        for path in (CAT_STASH, CAT_CLASH):
            groups = {g['name']: g for g in self.profiles[path]['proxy-groups']}
            for key, (label,) in cat.AI_MANUAL.items():
                g = groups[key]
                self.assertTrue(g['hidden'])
                self.assertEqual(g['type'], 'fallback')
                self.assertEqual(g['proxies'], ['首选 · ' + key, cat.TOP])
                self.assertEqual(g['interval'], 1200)
                g = groups['首选 · ' + key]
                self.assertEqual(g['interval'], 1200)
                self.assertEqual(g['url'], 'https://chatgpt.com/')
                self.assertEqual(g['use'], ['机场'])
                self.assertNotIn('DIRECT', g.get('proxies', []))
                matcher = re.compile(g['filter'])
                for name in ('DIRECT', key, '前缀' + label, label + ' 备用', label.swapcase()):
                    if name != label:
                        self.assertFalse(matcher.search(name))
                self.assertTrue(matcher.search(label))

    def test_previous_manual_selection_only_moves_to_an_exact_live_member(self):
        from selection_compat import selection_plan
        old = {'Jimmy · 手动节点': {'type': 'Selector', 'now': cat.MANUAL_EXIT}}
        current = {'手动节点': {'type': 'Selector', 'all': [cat.MANUAL_FIRST, '其他']},
                   cat.MANUAL_FIRST: {'type': 'URLTest', 'all': [cat.MANUAL_EXIT]}}
        self.assertEqual(selection_plan(old, current), ({'手动节点': cat.MANUAL_FIRST}, set()))
        current[cat.MANUAL_FIRST]['all'] = ['REJECT']
        self.assertEqual(selection_plan(old, current), ({}, {'手动节点'}))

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
                                  if g['type'] == 'select' and g.get('proxies')}
            download = {'规则下载':'下载优选'}
            self.assertEqual(defaults(b), {
                **download,
                '总代理':'AI组', '手动节点':'美国-IEPL 01', 'AI组':'AI Top7', 'TikTok':'日本',
                'Netflix':'美国', 'YouTube':'美国', 'Telegram':'自动节点', 'Apple':'DIRECT',
                'Microsoft':'DIRECT', '未匹配流量':'AI组', '国内直连':'DIRECT',
                '广告拦截':'REJECT', 'Adobe':'DIRECT'})
            self.assertEqual(defaults(a), {
                **download,
                '总代理':'AI组', 'AI组':'AI Top12', 'TikTok':'日本', 'Netflix':'美国',
                'YouTube':'美国', 'Telegram':'自动节点', 'Apple':'DIRECT',
                'Microsoft':'DIRECT', '未匹配流量':'AI组', '国内直连':'DIRECT',
                '广告拦截':'REJECT', 'Adobe':'DIRECT'})

    def test_same_visible_services_and_shared_choices_across_all_deliveries(self):
        menus = [{g['name']: g for g in cfg['proxy-groups'] if not g.get('hidden')}
                 for cfg in self.profiles.values()]
        self.assertEqual(len(menus), 4)
        for menu in menus:
            self.assertEqual(set(menu), set(menus[0]))
            self.assertEqual(len(menu), 14)
            for name in menu.keys() - {'AI组', '手动节点'}:
                self.assertEqual(menu[name]['type'], 'select')
                items = menu[name]['proxies']
                common = set.intersection(*(set(m[name]['proxies']) for m in menus))
                self.assertEqual([n for n in items if n in common],
                                 [n for n in menus[0][name]['proxies'] if n in common], name)

    def test_members_and_manual_boundaries(self):
        approved = sum(cat.REGIONS.values(), ())
        self.assertEqual(len(set(approved)), 88)
        self.assertEqual([len(v) for v in cat.REGIONS.values()], [58, 10, 12, 4, 2, 2])
        self.assertEqual(len(set(cat.FAST)), 7)
        self.assertEqual([n.split('|')[1] for n in cat.FAST], [
            '香港家宽-中转 01', '台湾-IEPL 02', '马来西亚-IEPL 02', '日本原生-IEPL 01',
            '马来西亚-IEPL 01', '泰国-IEPL 01', '台湾-进阶IEPL 02'])
        self.assertEqual(tuple(cat.AI_MANUAL), ('日本原生-直连', '韩国家宽-IEPL 03', '台湾-IEPL 02'))
        self.assertFalse(set(sum(cat.AI_MANUAL.values(), ())) & set(sum(cat.TIERS.values(), ())))
        self.assertIn('🇸🇬|新加坡-进阶IEPL 02', cat.SHORTCUTS['新加坡'])
        self.assertIn('🇯🇵|日本原生-直连', cat.SHORTCUTS['日本'])
        self.assertFalse(any('印度' in n for n in cat.FAST))
        self.assertIn('🇮🇳|印度-IEPL 01', cat.REGIONS['亚洲'])
        self.assertEqual(len(set(sum(cat.TIERS.values(), ()))), 7)
        self.assertEqual(list(cat.TIERS.values()), [
            ('🇺🇸|美国-进阶中转 01', '🇺🇸|美国-进阶IEPL 02'),
            ('🇬🇧|英国-IEPL 02',), ('🇬🇧|英国-IEPL 01',), ('🇮🇹|意大利-IEPL 02',),
            ('🇲🇾|马来西亚-IEPL 01', '🇰🇷|韩国家宽-IEPL 02')])
        retired = ('🇩🇪|德国-IEPL 01', '🇩🇪|德国-IEPL 02')
        self.assertTrue(set(retired).isdisjoint(approved))
        names = set(approved + CHANGED + UNPROVEN + retired)
        for path, prefix in PROFILES:
            if path not in (CAT_STASH, CAT_CLASH):
                continue
            groups = {g['name'].removeprefix(prefix): g for g in self.profiles[path]['proxy-groups']}
            self.assertNotIn('稳定节点自动', groups)
            self.assertNotIn('其他地区', groups)
            self.assertNotIn('use', groups['总代理'])
            self.assertEqual(groups['总代理']['proxies'], [prefix+n for n in
                ('AI组', '最优速组', *cat.SHORTCUTS, *cat.REGIONS, '自动节点', '手动节点')] + ['DIRECT', 'REJECT'])
            tiktok = ('日本', *(n for n in curated_pools.TIKTOK_CHOICES if n != '日本'))
            for key, choices in [('AI组', (cat.TOP, '自动节点', *cat.AI_MANUAL, '韩国固定')), ('TikTok', tiktok),
                                 (cat.TOP, cat.TIERS)]:
                if key == cat.TOP and path == CAT_STASH:
                    choices = ['美国优先','英国首选','英国后备','意大利后备','马来西亚后备','韩国后备']
                self.assertEqual(groups[key]['type'], 'fallback' if key == cat.TOP else 'select')
                self.assertEqual(groups[key]['proxies'], [prefix+n for n in choices])
                self.assertNotIn('use', groups[key])
            for key in ('手动节点', '自动节点'):
                regex = re.compile(groups[key]['filter'])
                self.assertTrue(all(regex.search(n) for n in names))
                self.assertFalse(any(regex.search(n) for n in ('套餐到期: 2030', '距离下次重置: 5天', '剩余流量: 10 GB')))
                self.assertEqual(groups[key]['use'], ['机场'])
            skip = re.compile(groups['手动节点']['exclude-filter'])
            self.assertEqual([n for n in names if skip.search(n)], ['🇺🇸|美国-IEPL 01'])
            pools = {**cat.TIERS, **cat.AI_MANUAL, **cat.SHORTCUTS, **cat.REGIONS,
                     '最优速组': cat.FAST, cat.FIXED: ('🇰🇷|韩国家宽-IEPL 03',), cat.MANUAL_FIRST: (cat.MANUAL_EXIT,)}
            if path == CAT_STASH:
                from stash_fallback import ai_tiers, speed_tiers
                pools.pop('亚洲后备')
                pools.pop('最优速组')
                pools.update(ai_tiers(True))
                pools.update(speed_tiers(True))
                self.assertEqual(sum(ai_tiers(True).values(), ()), sum(cat.TIERS.values(), ()))
                self.assertEqual(groups['最优速组']['proxies'], ['优速 · '+n for n in ('香港','台湾','马来西亚','日本','泰国')])
                self.assertCountEqual(sum(speed_tiers(True).values(), []), cat.FAST)
            for key in cat.AI_MANUAL:
                pools['首选 · ' + key] = pools.pop(key)
            for key, expected in pools.items():
                g = groups[key]
                self.assertEqual(g['use'], ['机场'])
                self.assertNotIn('include-all', g)
                self.assertEqual(g['type'], 'url-test')
                self.assertEqual(g['tolerance'], 200 if key in groups[cat.TOP]['proxies'] else 50)
                self.assertEqual(g['empty-fallback'] if 'clash' in path else g['proxies'][0], 'REJECT')
                regex = re.compile(g['filter'])
                self.assertEqual({n for n in names if regex.search(n)}, set(expected), key)
                self.assertFalse(set(expected) - set(approved))

    def test_domestic_ai_dns_and_offline_routing(self):
        from stash_ai_guard import CN_AI_SUFFIXES
        for path, cfg in self.profiles.items():
            policy = cfg['dns']['nameserver-policy']
            local = ['https://dns.alidns.com/dns-query', 'https://doh.pub/dns-query']
            abroad = [s + ('#AI组' if 'clash' in path else '') for s in AI_RESOLVERS]
            empty = {k: [] for k in cfg['rule-providers']}
            for h in ('doubao.com', 'doubaoapps.com', 'doubaocdn.com', 'qianwen.com',
                      'qianwen.aliyun.com', 'tongyi.com', 'kimi.com', 'moonshot.cn',
                      'yuanbao.tencent.com', 'deepseek.com', 'deepseeksvc.com', 'wenxin.baidu.com'):
                self.assertIn(h, CN_AI_SUFFIXES)
            for h in CN_AI_SUFFIXES:
                self.assertEqual(policy['+.' + h], local)
                self.assertNotIn('DOMAIN-SUFFIX,' + h + ',AI组', cfg['rules'])
                for host in (h, 'fixture.' + h):
                    for sets in (empty, {**empty, '国内AI': ['DOMAIN-SUFFIX,' + h]}):
                        self.assertEqual(decision(cfg, sets, host)[:2], ('DIRECT', 'inline'), host)
            for h in ('qwen.com', 'qwen.ai', 'qwenlm.ai', 'kimi.ai', 'moonshot.ai',
                      'chatgpt.com', 'meta.ai', 'coze.com'):
                self.assertEqual(policy['+.' + h], abroad)
                self.assertEqual(decision(cfg, empty, h)[0], 'AI组')
            for h in ('other.tencent.com', 'other.aliyun.com', 'notdoubao.com', 'kimi.com.invalid'):
                self.assertNotEqual(decision(cfg, empty, h)[0], 'DIRECT')
            for h in ('dns.alidns.com', 'doh.pub'):
                if 'stash' in path:
                    self.assertEqual(decision(cfg, empty, h)[0], 'DIRECT')

    def test_domain_precedence_before_shared_ip_rules(self):
        for path, cfg in self.profiles.items():
            rules = cfg['rules']
            sets = provider_rules(cfg)
            for kind, host, target in [('DOMAIN', 'r.stripe.com', '总代理'),
                                       ('DOMAIN', 'm.stripe.com', '总代理'),
                                       ('DOMAIN-SUFFIX', 'googlevideo.com', 'YouTube')]:
                slot = rules.index(f'{kind},{host},{target}')
                self.assertLess(rules.index('RULE-SET,基础广告,广告拦截'), slot)
                for mixed in ('RULE-SET,Twitter,TikTok', 'RULE-SET,Netflix,Netflix'):
                    self.assertLess(slot, rules.index(mixed))
                for sample in ([host, 'video.' + host] if kind == 'DOMAIN-SUFFIX' else [host]):
                    self.assertEqual(decision(cfg, sets, sample)[:2], (target, 'inline'), (path, sample))
            # Exercise the domain guard even when a shared IP matches first.
            for source, host, policy in [('Twitter', 'r1.googlevideo.com', 'YouTube'),
                                         ('Netflix', 'r.stripe.com', '总代理'),
                                         ('Netflix', 'm.stripe.com', '总代理')]:
                mixed = {**sets, source: ['IP-CIDR,192.0.2.0/24,no-resolve']}
                self.assertEqual(decision(cfg, mixed, host, '192.0.2.10')[:2], (policy, 'inline'))
                self.assertEqual(decision(cfg, mixed, 'other.invalid', '192.0.2.10')[1], source)
            domestic = {**sets, '国内服务': ['DOMAIN-SUFFIX,hoyoverse.com']}
            self.assertEqual(decision(cfg, domestic, 'api-account-os.hoyoverse.com')[:2], ('总代理', 'inline'))
            self.assertEqual(decision(cfg, domestic, 'shared.hoyoverse.com')[0], 'DIRECT')
            self.assertEqual(decision(cfg, sets, 'js.stripe.com')[0], 'AI组')
            for domain in ('stripe.com', 'aihorde.net'):
                self.assertFalse(any(r.startswith('DOMAIN-SUFFIX,' + domain + ',') for r in rules))
            for sample in ('other.aihorde.net', 'r.stripe.com.invalid', 'notgooglevideo.com'):
                self.assertNotEqual(decision(cfg, sets, sample)[1], 'inline')

    def test_ai_inline_and_paired_dns_without_remote_domains(self):
        for path, prefix in PROFILES:
            cfg = self.profiles[path]
            # Remove the four remote AI domain lists without modifying the on-disk snapshots.
            sets = provider_rules(cfg)
            for source in ('海外AI', '海外AI补充', '国内AI', 'Apple智能'):
                sets[source] = []
            dns = cfg['dns']['nameserver-policy']
            resolvers = [url + ('#AI组' if 'clash' in path else '') for url in AI_RESOLVERS]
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
                self.assertEqual(decision(cfg, sets, h)[0], 'DIRECT' if 'clash' in path else '广告拦截', h)
