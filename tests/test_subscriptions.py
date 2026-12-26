"""Public upstream migration invariants; no private subscriptions or live network."""
import copy,json,subprocess,sys,tempfile,unittest,hashlib
from pathlib import Path
from unittest.mock import patch
import yaml
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'tools'))
import provider_sources as p
import cloud_update as cloud
import validate as v

class Subscriptions(unittest.TestCase):
    def test_ai_app_and_widget_routes_do_not_depend_on_match_or_the_parent_app(self):
        from airports import PROFILES
        from stash_ai_guard import APP_AUTH, APP_SUFFIXES, RTC_HOSTS, AI_RESOLVERS
        for filename, _ in PROFILES:
            config = v.load(filename)
            resolvers = [s+'#AI组' if 'clash' in filename else s for s in AI_RESOLVERS]
            dns = config['dns']['nameserver-policy']
            # An installed selector can keep DIRECT. Exercise cold starts too.
            config['rules'][-1] = 'MATCH,DIRECT'
            with patch.object(v, 'provider_rules', return_value={k:[] for k in config['rule-providers']}):
                for host in ('ios.chat.openai.com', 'ws.chatgpt.com', 'auth.openai.com',
                             'files.oaiusercontent.com', 'cdn.oaistatic.com', 'gemini.google.com',
                             'api.anthropic.com', 'api.perplexity.ai', 'grok.com', 'qwen.ai',
                             'hatch-api.meta.ai', 'copilot.microsoft.com', 'kimi.ai',
                             *APP_AUTH, *RTC_HOSTS):
                    self.assertEqual(v.route(config, host, country='CN'), 'AI组', (filename,host))
                for host in APP_AUTH + RTC_HOSTS:
                    self.assertEqual(dns[host], resolvers)
                for host in APP_SUFFIXES:
                    self.assertEqual(v.route(config, 'api.'+host, country='CN'), 'AI组')
                    self.assertEqual(dns['+.'+host], resolvers)
                for host in ('unrelated.googleapis.com','api.apple-cloudkit.com','stun.qq.com',
                             'api.revenuecat.com.invalid','notchatgpt.com','other.cloudflare.com'):
                    self.assertNotEqual(v.route(config,host), 'AI组', host)

    def test_muse_and_shared_services_on_both_airports(self):
        from airports import PROFILES
        from stash_ai_guard import AI_RESOLVERS
        from build_clash import RULE_DOWNLOAD, RULE_EXITS
        import re
        for filename, _ in PROFILES:
            config = v.load(filename)
            clash = 'clash' in filename
            policy = config['dns']['nameserver-policy']
            ai = [url+'#AI组' if clash else url for url in AI_RESOLVERS]
            probes = {
                'muse.ai': '+.muse.ai', 'hatch-api.meta.ai': '+.meta.ai',
                'graph.meta.ai': '+.meta.ai', 'ar.graph.meta.com': 'ar.graph.meta.com',
                'www.meta.com': 'www.meta.com', 'graph.facebook.com': 'graph.facebook.com',
                'www.facebook.com': 'www.facebook.com',
                'scontent-lax7-1.xx.fbcdn.net': '+.xx.fbcdn.net',
            }
            for host, key in probes.items():
                self.assertEqual(policy[key], ai)
                self.assertEqual(v.route(config, host, country='CN'), 'AI组', (filename, host))
            with patch.object(v, 'provider_rules', return_value={k: [] for k in config['rule-providers']}):
                for host in probes:
                    self.assertEqual(v.route(config, host, country='CN'), 'AI组', host)
                for host in ('m.facebook.com', 'other.fbcdn.net', 'accountscenter.meta.com',
                             'connect.facebook.net', 'graph.instagram.com', 'accountscenter.instagram.com'):
                    self.assertEqual(v.route(config, host), 'AI组', host)
                for host in ('notmeta.ai', 'www.facebook.com.example.org', 'notfacebook.com'):
                    self.assertNotEqual(v.route(config, host), 'AI组', host)
            for host, expected in [('m.facebook.com','AI组'), ('www.instagram.com','TikTok'),
                                   ('analytics.tiktok.com','广告拦截'), ('www.jd.com','DIRECT'),
                                   ('prod.do.dsp.mp.microsoft.com','Microsoft'),
                                   ('substrate.office.com','Microsoft'), ('api.revenuecat.com','AI组')]:
                self.assertEqual(v.route(config, host), expected, (filename, host))
            with patch.object(v,'provider_rules', return_value={
                    k: ['DOMAIN,pixel.facebook.com'] if k == '基础广告' else []
                    for k in config['rule-providers']}):
                self.assertEqual(v.route(config,'pixel.facebook.com'), '广告拦截')
            groups = {g['name']: g for g in config['proxy-groups']}
            if not clash:
                self.assertFalse(groups[RULE_DOWNLOAD]['hidden'])
                continue
            self.assertEqual(groups[RULE_DOWNLOAD], dict(name='规则下载', type='select', hidden=False,
                proxies=['下载优选','DIRECT','自动节点','手动节点']))
            group = groups['下载优选']
            self.assertTrue(group['hidden'])
            self.assertEqual(group['type'], 'fallback')
            self.assertTrue(group['lazy'])
            self.assertEqual(group['use'], ['机场'])
            self.assertEqual(group['empty-fallback'], 'REJECT')
            self.assertTrue(all(p['proxy'] == RULE_DOWNLOAD for p in config['rule-providers'].values()))
            self.assertNotEqual(config['proxy-providers']['机场']['proxy'], RULE_DOWNLOAD)
            self.assertFalse(any(RULE_DOWNLOAD in r for r in config['rules']))
            edition = 'cat' if 'cat' in filename else 'ncloud'
            for key, names in RULE_EXITS.items():
                for name in names:
                    self.assertEqual(bool(re.search(group['filter'], name)), key == edition)
                    self.assertIsNone(re.search(group['filter'], name+' plus'))

    def test_stash_download_selector_routes_actual_resources_without_remote_rules(self):
        from airports import CAT_STASH, NCLOUD_STASH
        from urllib.parse import urlsplit
        import re
        for filename, accepted in [
            (CAT_STASH, {'🇯🇵|日本原生-IEPL 02', '🇺🇸|美国-IEPL 02'}),
            (NCLOUD_STASH, {'日本 B', '美国 E'}),
        ]:
            config = v.load(filename)
            groups = {g['name']: g for g in config['proxy-groups']}
            self.assertEqual(groups['规则下载'], dict(name='规则下载', type='select',
                hidden=False, proxies=['下载优选', 'DIRECT', '自动节点', '手动节点']))
            child = groups['下载优选']
            self.assertTrue(child['hidden'])
            self.assertEqual(child['type'], 'fallback')
            self.assertTrue(child['lazy'])
            self.assertEqual(child['proxies'],['下载 · 日本','下载 · 美国'])
            leaves=[groups[k] for k in child['proxies']]
            for g in leaves:
                self.assertEqual(g['use'], ['机场'])
                self.assertEqual(g['proxies'], ['REJECT'])
                self.assertEqual(g['type'], 'url-test')
            candidates = {'🇯🇵|日本原生-IEPL 02', '🇺🇸|美国-IEPL 02', '日本 B', '美国 E', 'HKG M',
                          'DIRECT', '自动节点', 'REJECT'} | {n+' plus' for n in accepted}
            self.assertEqual({n for n in candidates if any(re.search(g['filter'], n) for g in leaves)}, accepted)
            self.assertRegex(next(n for n in accepted if '日本' in n), leaves[0]['filter'])
            expected = 'DOMAIN,raw.githubusercontent.com,规则下载'
            self.assertEqual([r for r in config['rules'] if '规则下载' in r], [expected])
            self.assertLess(config['rules'].index(expected), next(i for i,r in
                enumerate(config['rules']) if r.startswith('RULE-SET,')))
            self.assertNotIn('proxy',config['proxy-providers']['机场'])
            hosts = {urlsplit(p['url']).hostname for field in ('rule-providers','script-providers')
                     for p in config[field].values()}
            self.assertEqual(hosts, {'raw.githubusercontent.com'})
            config['rules'][-1] = 'MATCH,DIRECT'
            with patch.object(v, 'provider_rules', return_value={k:[] for k in config['rule-providers']}):
                for host in hosts:
                    self.assertEqual(v.route(config, host, country='CN'), '规则下载')
                for other in ('github.com','api.github.com','raw.githubusercontent.com.example.org',
                              'cdn.raw.githubusercontent.com','example.invalid','chatgpt.com'):
                    self.assertNotEqual(v.route(config, other), '规则下载')

    def test_stash_ai_dns_has_no_domestic_race_and_pins_resolver_transport(self):
        from stash_ai_guard import AI_SUFFIXES, AI_RESOLVERS, BOOTSTRAP
        config=v.load('config/stash.yaml')
        dns=config['dns']
        self.assertTrue(dns['follow-rule'])
        self.assertEqual(dns['default-nameserver'],list(BOOTSTRAP))
        self.assertEqual(dns['proxy-server-nameserver'],list(BOOTSTRAP))
        self.assertNotIn('fallback',dns)
        for host in AI_SUFFIXES:
            self.assertEqual(dns['nameserver-policy']['+.'+host],list(AI_RESOLVERS))
        self.assertTrue(any(key.startswith('rule-set:') and '国内AI' in key.split(':', 1)[1].split(',')
                            for key in dns['nameserver-policy']))
        # Deliberately inject CN GeoIP and competing rejecting rule providers.
        # Resolver transport must still use the exact AI selector, without
        # inheriting MATCH/ads or a builtin bypass.
        poisoned={name:['IP-CIDR,0.0.0.0/0'] for name in config['rule-providers']}
        with patch.object(v,'provider_rules',return_value=poisoned):
            for address in ['1.1.1.1','8.8.8.8']:
                self.assertEqual(v.route(config,address=address,country='CN'),'AI组')
        for host in ['dns.alidns.com','doh.pub']:
            self.assertEqual(v.route(config,host,country='ZZ'),'DIRECT')
        groups={g['name']:g for g in config['proxy-groups']}
        for name in ['美国','日本','台湾']:
            self.assertEqual(groups[name]['proxies'],['REJECT'])
            self.assertEqual(groups[name]['type'],'url-test')
        self.assertEqual(groups['AI组']['type'],'select')
        self.assertFalse(config['ipv6'])

    def test_ai_network_and_dns_share_a_selector_with_explicit_emergency_mode(self):
        import re
        from stash_ai_guard import AI_RESOLVERS
        from curated_pools import name_filter
        regions = {
            '美国优先': ('美国 A', '美国 B', '美国 C', '美国 E', '美国 H', '美国 I'),
            '欧洲后备': ('德国', '西班牙', '英国 B'),
            '亚洲后备': ('台湾 B', '台湾 D', '日本 A'),
        }
        members = [node for names in regions.values() for node in names]
        self.assertEqual(len(set(members)), 12)
        for filename, prefix in [('stash.yaml', ''), ('clash-verge-auto.yaml', '')]:
            config = v.load('config/' + filename)
            target = prefix + 'AI组'
            groups = {group['name']: group for group in config['proxy-groups']}
            self.assertTrue({prefix+'海外AI', prefix+'GeminiClaude'}.isdisjoint(groups))
            pivot = groups[target]
            self.assertEqual(pivot, {'name':target, 'type':'select',
                                     'proxies':[prefix+'AI Top12', prefix+'自动节点']})
            self.assertTrue(all(prefix+'AI · '+r not in groups for r in ('美国','新加坡','日本')))
            self.assertNotIn(prefix+'AI top8',groups)
            default = groups[prefix+'AI Top12']
            emergency = groups[prefix+'自动节点']
            if filename == 'stash.yaml':
                self.assertEqual(default['type'], 'fallback')
                self.assertEqual(default['proxies'],['美国优先','德国后备','西班牙后备','英国后备','台湾后备','日本后备'])
                tiers=[members[:6],members[6:7],members[7:8],members[8:9],members[9:11],members[11:]]
                for key, allowed in zip(default['proxies'],tiers,strict=True):
                    self.assertEqual(groups[key]['filter'], name_filter(allowed, False))
                    self.assertEqual(groups[key]['proxies'], ['REJECT'])
                self.assertEqual(emergency['type'], 'url-test')
                self.assertEqual(emergency['use'], ['机场'])
                for name in [*members, '美国 G', '新加坡 C', 'HKG B', '美国 B 备用']:
                    self.assertEqual(any(re.search(groups[k]['filter'], name) for k in default['proxies']), name in members)
                    self.assertRegex(name, emergency['filter'])
            else:
                self.assertEqual(default['type'], 'fallback')
                self.assertEqual(default['proxies'], [prefix+k for k in regions])
                self.assertFalse(set(default) & {'use', 'include-all', 'filter', 'tolerance'})
                self.assertEqual(emergency['type'], 'url-test')
                if 'clash' in filename:
                    self.assertEqual(emergency['expected-status'], 204)
                    self.assertTrue(emergency['include-all'])
                else:
                    self.assertEqual(emergency['use'], ['机场'])
                for group in [default, *(groups[prefix+k] for k in regions)]:
                    self.assertEqual(group['url'], 'https://chatgpt.com/')
                    self.assertEqual(group['interval'], 180)
                    self.assertFalse(group.get('lazy', True))
                    self.assertTrue(group['hidden'])
                    if 'clash' in filename:
                        self.assertEqual(group['expected-status'], 200)
                for region,allowed in regions.items():
                    pool=groups[prefix+region]
                    self.assertEqual(pool['type'], 'url-test')
                    self.assertEqual(pool['filter'], name_filter(allowed))
                    self.assertEqual(pool['use'], ['机场'])
                    self.assertFalse(pool.get('include-all', False))
                    for name in [*members, '美国 G', '美国 D', '新加坡 C', 'HKG B', '香港 4 直连 CTCM',
                                 '日本 B', '新加坡 A', '美国 B 备用', '德国 B', '台湾 D 1', '西班牙加速']:
                        self.assertEqual(bool(re.search(pool['filter'],name)), name in allowed, name)
                        self.assertRegex(name, emergency['filter'])
                    if 'clash' in filename:
                        self.assertEqual(pool['empty-fallback'], 'REJECT')
                        self.assertFalse(pool.get('proxies'))
                    else:
                        self.assertEqual(pool['proxies'], ['REJECT'])
            for name in ('剩余流量：12 GB', '跳转域名(请勿连接)', '套餐到期：测试'):
                self.assertNotRegex(name, emergency['filter'])
            resolvers = [url + '#' + target for url in AI_RESOLVERS] if 'clash' in filename else list(AI_RESOLVERS)
            policy = config['dns']['nameserver-policy']
            for rule in config['rules']:
                fields = rule.split(',')
                if len(fields) < 3 or fields[2] != target:
                    continue
                kind, value = fields[:2]
                if kind == 'RULE-SET' and 'no-resolve' in fields:
                    self.assertNotIn('rule-set:' + value, policy)
                elif kind in ('DOMAIN', 'DOMAIN-SUFFIX', 'RULE-SET'):
                    key = {'DOMAIN':'', 'DOMAIN-SUFFIX':'+.', 'RULE-SET':'rule-set:'}[kind] + value
                    self.assertEqual(policy[key], resolvers, key)

    def test_every_reviewed_ai_rule_is_available_on_first_start_without_providers(self):
        from airports import PROFILES
        for filename, prefix in PROFILES:
            config = v.load(filename)
            target = prefix + 'AI组'
            sets = v.provider_rules(config)
            # Collect only rules ahead of the first competing non-LAN provider.
            boundary = config['rules'].index('RULE-SET,系统直连例外,DIRECT')
            inline = set(config['rules'][:boundary])
            for name in ('海外AI', '海外AI补充', '国内AI', 'Apple智能', 'OpenAI语音'):
                for entry in sets[name]:
                    kind, value, *options = entry.split(',')
                    from stash_ai_guard import domestic_ai
                    policy = 'DIRECT' if domestic_ai(value) else target
                    expected = ','.join([kind, value, policy, *options])
                    self.assertIn(expected, inline, msg=f'{filename}: cold-start miss {entry}')

    def test_realtime_hosts_precede_providers_and_keep_the_ai_resolver(self):
        from airports import PROFILES
        from app_route_audit import decision
        from stash_ai_guard import AI_RESOLVERS
        expected = ('chatgpt.com', 'openai.com', 'oaistatic.com', 'oaiusercontent.com',
                    'chatgpt.livekit.cloud', 'turn.livekit.cloud', 'host.livekit.cloud')
        for filename, prefix in PROFILES:
            with self.subTest(profile=filename):
                config = v.load(filename)
                target = prefix + 'AI组'
                dns = config['dns']['nameserver-policy']
                resolvers = [url + '#' + target if 'clash' in filename else url for url in AI_RESOLVERS]
                rules = config['rules']
                first_set = next(i for i, r in enumerate(rules) if r.startswith('RULE-SET,'))
                empty = {name: [] for name in config['rule-providers']}
                for suffix in expected:
                    route = 'DOMAIN-SUFFIX,' + suffix + ',' + target
                    self.assertLess(rules.index(route), first_set)
                    self.assertEqual(rules.count(route), 1)
                    self.assertEqual(dns['+.' + suffix], resolvers)
                    for host in (suffix, 'fixture.' + suffix):
                        self.assertEqual(decision(config, empty, host)[:2], (target, 'inline'))
                for host in ('ws.chatgpt.com', 'api.openai.com', 'files.oaiusercontent.com'):
                    self.assertEqual(decision(config, empty, host)[:2], (target, 'inline'))
                for host in ('other.livekit.cloud', 'turn.livekit.cloud.example.invalid',
                             'notchatgpt.com', 'chatgpt.com.example.invalid'):
                    self.assertNotEqual(decision(config, empty, host)[0], target)
                self.assertNotIn('+.livekit.cloud', dns)
                self.assertEqual(decision(config, empty, 'ws.chatgpt.com', '192.168.1.1')[0], 'DIRECT')

    def test_pool_tolerances_and_ai_probe_intervals(self):
        from curated_pools import LEAF_MEMBERS, AI_REGIONS
        expected = dict.fromkeys(('自动节点','美国','日本','香港','台湾','新加坡','其他地区','欧洲',*LEAF_MEMBERS), 50)
        expected.update(dict.fromkeys(AI_REGIONS,200))
        for path, prefix in [('config/stash.yaml',''), ('config/clash-verge-auto.yaml','')]:
            with self.subTest(path=path):
                groups = v.load(path)['proxy-groups']
                if path == 'config/stash.yaml':
                    by_name = {g['name']: g for g in groups}
                    order = by_name['AI Top12']['proxies']
                    self.assertEqual(by_name['最优速组']['proxies'],['优速 · 香港','优速 · 美国','优速 · 日本'])
                    for g in groups:
                        self.assertNotIn('policy-priority', g)
                        if g['type']=='url-test':
                            self.assertEqual(g['tolerance'],200 if g['name'] in order else 50)
                    continue
                self.assertEqual({g['name']:g['tolerance'] for g in groups if g['type']=='url-test'},
                                 {prefix + name: ms for name,ms in expected.items()})
                for group in groups:
                    if group['name'].removeprefix(prefix) in LEAF_MEMBERS:
                        self.assertEqual(group['interval'], 180)


    def test_only_manual_exposes_airport_nodes(self):
        for filename, prefix in [('stash.yaml', ''), ('clash-verge-auto.yaml', '')]:
            groups = {g['name']: g for g in v.load('config/' + filename)['proxy-groups']}
            for name, group in groups.items():
                if group.get('hidden'):
                    continue
                with self.subTest(profile=filename, group=name):
                    exposes_nodes = bool(group.get('use') or group.get('include-all'))
                    visible = {prefix+'手动节点'}
                    self.assertEqual(exposes_nodes, name in visible)
                    self.assertTrue(set(group.get('proxies', [])) <= set(groups) | {'DIRECT','REJECT'})
            self.assertEqual(groups[prefix+'手动节点'].get('proxies',[]), [])
            self.assertEqual(groups[prefix+'总代理']['proxies'], [prefix+n if n not in ('REJECT','DIRECT') else n
                for n in ('AI组','最优速组','美国','日本','香港','台湾','新加坡','欧洲','其他地区','自动节点','手动节点','DIRECT','REJECT')])

    def test_retired_service_selectors_cannot_pin_the_native_stable_pool(self):
        for filename,prefix in [('stash.yaml',''),('clash-verge-auto.yaml','')]:
            config=v.load('config/'+filename)
            groups={g['name']:g for g in config['proxy-groups']}
            self.assertEqual(groups[prefix+'AI组']['type'],'select')
            for name in ('GPT 服务优选','TikTok 服务检测组','ai','AI最速组','Claude','Gemini','GeminiClaude','海外AI'):
                self.assertNotIn(prefix+name,groups)
            self.assertNotIn('cron',config)

    def test_tiktok_is_a_manual_group_selector(self):
        for filename,prefix in [('stash.yaml',''),('clash-verge-auto.yaml','')]:
            groups={g['name']:g for g in v.load('config/'+filename)['proxy-groups']}
            self.assertEqual(groups[prefix+'TikTok'],dict(name=prefix+'TikTok',type='select',
                proxies=[prefix+n for n in ('日本','AI组','自动节点','台湾','香港','新加坡','欧洲')]))
            europe=groups[prefix+'欧洲']
            self.assertEqual(europe['type'],'url-test')
            for item in ('英国 A','英国 B','德国','西班牙','荷兰','意大利','俄罗斯 B','土耳其'):
                self.assertRegex(item,europe['filter'])
            for item in ('剩余流量：100 GB','美国 A','香港','台湾 B','加拿大','新加坡 C','印度','日本 A'):
                self.assertNotRegex(item,europe['filter'])

    def test_stash_chatgpt_core_survives_unloaded_or_rejecting_remote_sets(self):
        from stash_ai_guard import AI_SUFFIXES
        from app_route_audit import decision
        config=v.load('config/stash.yaml')
        for failed in [[],['DOMAIN-SUFFIX,chatgpt.com','DOMAIN-SUFFIX,openai.com']]:
            payload={name:failed for name in config['rule-providers']}
            with patch.object(v,'provider_rules',return_value=payload):
                # Keep the deliberate system/LAN exceptions, not a broad bypass.
                payload['海外AI'] = []
                payload['海外AI补充'] = []
                payload['国内AI'] = []
                for host in AI_SUFFIXES:
                    for prefix in ['', 'auth.', 'ws.']:
                        self.assertEqual(v.route(config,prefix+host,country='CN'),'AI组')
                        self.assertEqual(decision(config,payload,prefix+host)[0],'AI组')
                self.assertNotEqual(v.route(config,'chatgpt.com.attacker.invalid',country='CN'),'AI组')
        self.assertEqual(v.route(config,'chatgpt.com','192.168.1.1'),'DIRECT')

    def test_stash_native_shared_health_has_one_target_without_controller_credentials(self):
        config=v.load('config/stash.yaml')
        provider=config['proxy-providers']['机场']
        self.assertEqual(provider['benchmark-url'],'https://chatgpt.com/')
        self.assertEqual(provider['benchmark-timeout'],3)
        self.assertEqual(provider['health-check']['url'],'https://chatgpt.com/')
        for group in config['proxy-groups']:
            if group['type'] in ('url-test','fallback'):
                self.assertEqual(group['url'],'https://chatgpt.com/')
                if group['name'] in ('AI Top12','美国优先','亚洲后备','欧洲后备','最优速组'):
                    self.assertEqual(group['interval'],180)
        self.assertNotIn('secret',config)
        self.assertNotIn('external-controller',config)
        self.assertNotIn('cron',config)

    def test_both_service_routes_retain_offline_coverage_and_ad_priority(self):
        from stash_ai_guard import AI_SUFFIXES, TIKTOK_ENTRY_HOSTS
        from app_route_audit import decision
        for config_name, prefix in [('stash', ''), ('clash-verge-auto', '')]:
            cfg = v.load('config/' + config_name + '.yaml')
            data = {k: [] for k in cfg['rule-providers']}
            for key in AI_SUFFIXES:
                self.assertEqual(decision(cfg, data, 'auth.' + key)[0], prefix + 'AI组')
            for host in TIKTOK_ENTRY_HOSTS:
                self.assertEqual(decision(cfg, data, host)[0], prefix + 'TikTok')
            self.assertNotEqual(decision(cfg, data, 'www.tiktok.com.example.invalid')[0], prefix + 'TikTok')
            data['TikTok广告'] = ['DOMAIN,www.tiktok.com']
            self.assertEqual(decision(cfg, data, 'www.tiktok.com')[0], prefix + '广告拦截')

    def test_stash_guard_isolated_from_clash_and_private_provider(self):
        from stash_ai_guard import apply, for_clash
        from build_subscription import remote_integrated
        source=remote_integrated();before=copy.deepcopy(source)
        restored=for_clash(source,v.merged())
        # Reapplying to the pre-guard source neither mutates nor loses secrets
        # in a synthetic device map; no actual credentials are accessed.
        fixture=copy.deepcopy(restored)
        fixture['proxy-providers']['机场']['url']='https://device.example.invalid/private'
        untouched=copy.deepcopy(fixture)
        guarded=apply(fixture)
        self.assertEqual(fixture,untouched)
        self.assertEqual(guarded['proxy-providers']['机场']['url'],fixture['proxy-providers']['机场']['url'])
        self.assertEqual(guarded['proxy-providers']['机场']['benchmark-url'],'https://chatgpt.com/')
        self.assertEqual(source,before)
        clash=v.load('config/clash-verge-auto.yaml')
        self.assertNotIn('follow-rule',clash['dns'])
        self.assertIn('+.chatgpt.com',clash['dns']['nameserver-policy'])
        self.assertEqual(restored['dns'],v.merged()['dns'])

    def test_claude_web_with_unavailable_providers_and_competing_ads(self):
        from app_route_audit import decision
        from stash_ai_guard import AI_RESOLVERS
        domains = ('claude.ai', 'anthropic.com', 'claude.com', 'claudeusercontent.com')
        for filename, prefix in [('stash.yaml', ''), ('clash-verge-auto.yaml', '')]:
            cfg = v.load('config/' + filename)
            target = prefix + 'AI组'
            groups = {g['name']: g for g in cfg['proxy-groups']}
            self.assertEqual(groups[target]['type'], 'select')
            self.assertEqual(groups[target]['proxies'], [prefix+'AI Top12', prefix+'自动节点'])
            sets = {name: [] for name in cfg['rule-providers']}
            for host in ('claude.ai', 'portal.anthropic.com', 's-cdn.anthropic.com',
                         'assets-proxy.anthropic.com', 'claude.com', 'files.claudeusercontent.com',
                         'gemini.google.com', 'aistudio.google.com', 'geminiweb-pa.clients.google.com',
                         'accounts.google.com', 'oauth2.googleapis.com', 'login.microsoftonline.com',
                         'login.live.com', 'chatgpt.com'):
                self.assertEqual(decision(cfg, sets, host)[:2], (target, 'inline'))
            for host in ('claude.ai.example.org', 'notanthropic.com', 'accounts.google.com.example.org',
                         'cdn.jsdelivr.net', 'auth.chatgpt.com.example.org', 'oauth2.googleapis.com.example.org',
                         'googleapis.com', 'www.googleapis.com', 'sub.oauth2.googleapis.com'):
                self.assertNotEqual(decision(cfg, sets, host)[0], target)
            for name in ('基础广告', '系统直连例外', '通用代理'):
                sets[name] = ['DOMAIN,advertisement.claude.ai']
            self.assertEqual(decision(cfg, sets, 'advertisement.claude.ai')[0], target)
            policy = cfg['dns']['nameserver-policy']
            keys = {'+.' + host for host in domains} | {'accounts.google.com', 'oauth2.googleapis.com'}
            self.assertNotIn('+.oauth2.googleapis.com', policy)
            self.assertNotIn('+.googleapis.com', policy)
            if 'clash' in filename:
                self.assertEqual(cfg['dns']['proxy-server-nameserver'], cfg['dns']['nameserver'])
            expected = [r + '#' + target for r in AI_RESOLVERS] if 'clash' in filename else list(AI_RESOLVERS)
            for k in keys:
                self.assertEqual(policy[k], expected)

    def test_policy_order_groups_and_http_unchanged_by_splitting_sets(self):
        from build_subscription import remote_integrated
        # Compare source semantics before/after provider splitting; no old Git commit required.
        with patch('stash_ai_guard.apply', side_effect=lambda config: config):
            with patch.object(p, 'apply', side_effect=lambda config:config):
                old = remote_integrated()
            new = remote_integrated()
        reverse = {part['name']: name for name, parts in p.plan()['providers'].items() for part in parts}
        restored = []
        for rule in new['rules']:
            fields = rule.split(',')
            if fields[0] == 'RULE-SET':
                fields[1] = reverse.get(fields[1], fields[1])
            value = ','.join(fields)
            if not restored or restored[-1] != value:
                restored.append(value)
        self.assertEqual(restored,old['rules'])
        for key in ('proxy-groups','proxy-providers','http','script-providers','dns'):
            self.assertEqual(new[key],old[key],key)
        for name,parts in p.plan()['providers'].items():
            oldset=set(v.provider_rules(old)[name]);newset=set()
            for part in parts:newset.update(v.provider_rules(new)[part['name']])
            if name=='国内服务':
                additions=set(v.load('rules/vendor/china-geolocation.yaml')['payload'])|set(v.load('rules/vendor/qcloud.yaml')['payload'])
                self.assertEqual(oldset|additions,newset,name)
            elif name == '海外AI':
                additions = set(v.load('rules/vendor/ai-china.yaml')['payload']) | set(v.load('rules/vendor/ai-apple.yaml')['payload'])
                self.assertEqual(oldset | additions, newset, name)
            else:self.assertEqual(oldset,newset,name)

    def test_runtime_upstreams_are_mutable_but_offline_reference_is_explicit(self):
        config=v.load('config/clash-verge-auto.yaml')
        direct=[x for x in config['rule-providers'].values() if 'Panzm6111/' not in x['url']]
        self.assertEqual(len(direct),28)
        self.assertEqual(len(config['rule-providers']),38)
        for part in direct:
            self.assertIn(part['behavior'],{'domain','classical'})
            self.assertTrue((ROOT/p.reference_path(part['url'])).is_file())
        with self.assertRaises(ValueError):p.reference_path('https://unreviewed.example/rules.yaml')

    def test_native_fixture_conversion_does_not_widen_exact_domains(self):
        self.assertEqual(p.fixture_payload(['DOMAIN,one.invalid','DOMAIN-SUFFIX,two.invalid'],'domain'),['one.invalid','+.two.invalid'])
        with self.assertRaises(ValueError):p.fixture_payload(['IP-CIDR,1.1.1.0/24'],'domain')

    def test_cloud_converter_filters_only_reviewed_unsupported_kinds(self):
        rules,omitted=cloud.convert(b'payload: ["DOMAIN,one.invalid", "PROCESS-NAME,synthetic", "IP-ASN,123"]','classical_yaml')
        self.assertEqual(rules,['DOMAIN,one.invalid']);self.assertEqual(len(omitted),2)
        for data in [b'payload: []',b'payload: ["MATCH,DIRECT"]',b'payload: ["DOMAIN,one.invalid,DIRECT"]',b'payload: []\npayload: []']:
            with self.assertRaises((ValueError,cloud.m.MaintenanceError)):cloud.convert(data,'classical_yaml')

    def test_cloud_fetch_failure_cannot_write_checkout(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);(root/'plan.json').write_text('{}')
            with patch.object(cloud.m,'ensure_clean'),patch.object(cloud,'git',return_value='a'*40),patch.object(cloud,'plan',return_value={'cloud_sources':[{'manifest':'missing','output':'test','format':'classical_yaml'}]}):
                with self.assertRaises(FileNotFoundError):cloud.refresh(root)
            self.assertEqual(sorted(x.name for x in root.iterdir()),['plan.json'])

    def test_cloud_real_git_publication_and_no_change_second_run(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)/'repo';root.mkdir();remote=Path(tmp)/'remote.git'
            def cmd(*args):return subprocess.check_output(['git',*map(str,args)],stderr=subprocess.PIPE).decode().strip()
            cmd('init','--bare',remote);cmd('-C',root,'init','-b','main');cmd('-C',root,'config','user.name','Fixture');cmd('-C',root,'config','user.email','fixture@example.invalid');cmd('-C',root,'remote','add','origin',remote)
            cmd('-C',root,'config','core.autocrlf','false')
            for directory in ['tools','research','rules']:(root/directory).mkdir()
            (root/'tools/build_ads.py').write_text('# synthetic build: outputs already generated\n')
            (root/'LICENSE').write_text('fixture-license')
            (root/'PROGRESS.md').write_text('Fixture current\n<!-- sop-current-end -->\nHistory\n')
            (root/'research/last-cloud-update.json').write_text('{}')
            original=['DOMAIN,host'+str(i)+'.invalid' for i in range(10)]
            (root/'rules/fixture.yaml').write_text(yaml.safe_dump({'payload':original}))
            manifest={'upstream':{'license_file':'LICENSE'},'resources':[{'output':'rules/fixture.yaml','source_path':'rule/fixture.yaml'}]}
            (root/'research/sources.lock.json').write_text(json.dumps(manifest))
            (root/'research/community-sources.json').write_text(json.dumps({'resources':[],'aggregates':[]}))
            (root/'research/subscription-plan.json').write_text(json.dumps({'cloud_sources':[{'manifest':'research/sources.lock.json','output':'rules/fixture.yaml','format':'classical_yaml'}]}))
            (root/'.gitignore').write_text('.local/\n')
            files=['tools/build_ads.py','LICENSE','PROGRESS.md','research/last-cloud-update.json','rules/fixture.yaml','research/sources.lock.json','research/community-sources.json','research/subscription-plan.json','.gitignore']
            cmd('-C',root,'add','--',*files);cmd('-C',root,'commit','-m','baseline');cmd('-C',root,'push','origin','main')
            def fetch(url):return b'fixture-license' if url.endswith('/LICENSE') else yaml.safe_dump({'payload':original+['DOMAIN,new.invalid']}).encode()
            state=cloud.refresh(root,fetcher=fetch,resolver=lambda *_:'a'*40)
            self.assertEqual(state['status'],'updated')
            real_git=cloud.git
            def publication_git(path,*args):
                # actions/checkout uses the canonical remote without a .git suffix.
                if args==('remote','get-url','origin'):return 'https://github.com/Panzm6111/Jimmy-s-Stash-rules'
                return real_git(path,*args)
            with patch.object(cloud,'git',side_effect=publication_git):cloud.publish(root)
            self.assertEqual(cmd('-C',root,'rev-parse','HEAD'),cmd('--git-dir',remote,'rev-parse','refs/heads/main'))
            head=cmd('-C',root,'rev-parse','HEAD');self.assertEqual(cloud.refresh(root,fetcher=fetch,resolver=lambda *_:'a'*40)['status'],'no_changes');cloud.publish(root)
            self.assertEqual(cmd('-C',root,'rev-parse','HEAD'),head)

if __name__=='__main__':unittest.main()
