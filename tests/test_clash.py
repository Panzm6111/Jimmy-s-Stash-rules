"""Synthetic subscription conversion regressions; no personal data or network."""
import copy
import re
import json
from pathlib import Path
import subprocess
import sys
import unittest
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
from build_clash import render,global_merge,remote_profile,base_profile
from prepare_clash_bootstrap import prepare

class ClashChecks(unittest.TestCase):
    def test_adobe_functional_endpoints_precede_ads_without_claiming_shared_clouds(self):
        from validate import route, load
        hosts=['ims-na1.adobelogin.com','activate.adobe.com','lm.licenses.adobe.com',
               'ccmdls.adobe.com','assets.adobe.com','use.typekit.net','p.typekit.net',
               'stock.adobe.com','acrobat.adobe.com','lightroom.adobe.com',
               'api.frame.io','f.io','frameio-assets.s3.amazonaws.com',
               'adobegenuine.com',
               'adobe-services.com','adobe-identity.com','adobesunbreak.com']
        for path,target in [('config/stash.yaml','Adobe'),('config/clash-verge-auto.yaml','Jimmy · Adobe')]:
            config=load(path)
            for host in hosts:self.assertEqual(route(config,host,country='CN'),target,host)
            for host in ['unrelated.s3.amazonaws.com','notadobe.com']:
                self.assertNotEqual(route(config,host,country='ZZ'),target,host)
            self.assertEqual(route(config,'push2.eastmoney.com',country='ZZ'),'DIRECT')
            self.assertEqual(route(config,'analytics.tiktok.com'),target.replace('Adobe','广告拦截'))
            group=next(g for g in config['proxy-groups'] if g['name']==target)
            self.assertEqual(group['proxies'][0], 'DIRECT')

    def test_maintained_domestic_routes_override_broad_proxy_and_keep_foreign_services(self):
        from validate import route, load
        stash=load('config/stash.yaml')
        clash=load('config/clash-verge-auto.yaml')
        for config, domestic, ai, social in [(stash,'DIRECT','AI组','TikTok'),
                                              (clash,'DIRECT','Jimmy · AI组','Jimmy · TikTok')]:
            for host in ['eastmoneysec.com','eastmoneyloans.com',
                         'api.bilibili.com','api.m.jd.com','api.m.taobao.com',
                         'alibabacloud.com','quote.10jqka.com.cn']:
                self.assertEqual(route(config,host,country='ZZ'),domestic,host)
            self.assertEqual(route(config,'push2.eastmoney.com',country='ZZ'),'DIRECT')
            self.assertEqual(route(config,'push2his.eastmoney.com',country='ZZ'),'DIRECT')
            self.assertEqual(route(config,'api.weixin.qq.com',country='ZZ'),'DIRECT')
            self.assertEqual(route(config,'api.openai.com',country='ZZ'),ai)
            self.assertEqual(route(config,'www.tiktok.com',country='ZZ'),social)
        self.assertEqual(route(stash,'emdcadvertise.eastmoney.com'), '广告拦截')

    def test_verified_fallback_domains_keep_their_proxy_policy_without_widening(self):
        from validate import route, load
        for path, prefix in [('config/stash.yaml', ''), ('config/clash-verge-auto.yaml', 'Jimmy · ')]:
            with self.subTest(path=path):
                config = load(path)
                for host in ['www.grammarly.com', 'auth.grammarly.com', 'config.extension.grammarly.com',
                             'f-log.grammarly.io', 'mcp.sentinelx.app',
                             'mcp.desktopcommander.app', 'telemetry.desktopcommander.app']:
                    self.assertEqual(route(config, host, country='ZZ'), prefix + 'AI组', host)
                for host in ['notgrammarly.com', 'routing-audit-example.invalid',
                             'other.sentinelx.app', 'other.desktopcommander.app']:
                    self.assertEqual(route(config, host, country='ZZ'), prefix + '未匹配流量', host)
                for host in ['emcharts.dftzj.com', 'marketing.dfcfs.com',
                             'emres.dfcfw.com', 'push2.eastmoney.com', 'trade.1234567.com.cn']:
                    self.assertEqual(route(config, host, country='ZZ'), 'DIRECT', host)

    def test_private_bootstrap_preserves_settings_and_removes_null_node_fields(self):
        node={'name':'US fixture','type':'vless','flow':None,'port':443,'tls':False}
        private={'dns':{'enable':True},'proxy-providers':{'机场':{'url':'https://airport.example/fixture'}}}
        result=prepare({'proxies':[node]},private)
        self.assertEqual(result['dns'],private['dns'])
        provider=result['proxy-providers']['机场']
        self.assertNotIn('proxy',provider)
        self.assertNotIn('flow',provider['payload'][0])
        self.assertFalse(provider['payload'][0]['tls'])
        self.assertNotIn('payload',private['proxy-providers']['机场'])
        self.assertIsNone(node['flow'])
        with self.assertRaises(ValueError):prepare({'proxies':[]},private)
        with self.assertRaises(ValueError):prepare({'proxies':[node]},{})


    def test_generated_and_all_routes_preserved(self):
        for name, body in render().items():
            self.assertEqual((ROOT/name).read_text(encoding='utf-8'), body)
        stash = yaml.safe_load((ROOT/'config/stash.yaml').read_text(encoding='utf-8'))
        from stash_ai_guard import for_clash
        from validate import merged
        stash = for_clash(stash, merged())
        clash = base_profile()
        self.assertEqual(clash['rules'], stash['rules'])
        self.assertEqual(clash['proxy-groups'], stash['proxy-groups'])
        self.assertEqual(set(render()), {'config/clash-verge-auto.yaml'})
        for filename in ('config/clash-verge-auto.yaml',):
            config = yaml.safe_load((ROOT/filename).read_text(encoding='utf-8'))
            prefix = 'Jimmy · '
            groups = {g['name']:g for g in config['proxy-groups']}
            self.assertNotIn(prefix+'日本+美国', groups)
            pool = groups[prefix+'AI组']
            self.assertEqual(pool['type'], 'fallback')
            self.assertEqual(pool['interval'], 60)
            self.assertEqual(pool['url'], 'https://chatgpt.com/')
            from curated_pools import AI_REGIONS, MANUAL_DEFAULT, name_filter
            self.assertEqual(pool['proxies'], [prefix+name for name in AI_REGIONS])
            for name, members in AI_REGIONS.items():
                self.assertEqual(groups[prefix+name]['filter'], name_filter(members))
            for group in groups.values():
                self.assertEqual(group.get('proxies',[]).count(prefix+'AI组'), int(group['type']=='select' and group['name']!=prefix+'手动节点'))
                self.assertNotIn(prefix+'日本+美国', group.get('proxies',[]))
            self.assertEqual(groups[prefix+'手动节点'].get('proxies',[]), [prefix+MANUAL_DEFAULT])
            self.assertEqual(groups[prefix+'总代理']['proxies'][0], prefix+'最优速组')
            self.assertNotIn(prefix+'海外AI', groups)
            self.assertEqual(groups[prefix+'TikTok']['use'], ['机场'])
            for name in ('Apple','Microsoft','国内直连'):
                self.assertEqual(groups[prefix+name]['proxies'][0], 'DIRECT')
            self.assertEqual(groups[prefix+'广告拦截']['proxies'][0], 'REJECT')
        self.assertNotIn('http', clash)
        self.assertNotIn('script-providers', clash)
        self.assertEqual(clash['rule-providers']['基础广告']['url'], stash['rule-providers']['基础广告']['url'])
        self.assertEqual(len(clash['rule-providers']),39)
        self.assertEqual(len({p['path'] for p in clash['rule-providers'].values()}),39)
        self.assertTrue(all(p['type']=='http' and p['behavior'] in {'classical','domain'} and p['interval']==86400 for p in clash['rule-providers'].values()))
        self.assertTrue(all(r.split(',')[0] in {'RULE-SET','GEOIP','MATCH','DOMAIN','DOMAIN-SUFFIX','DOMAIN-KEYWORD','IP-CIDR','IP-CIDR6'} for r in clash['rules']))



    def test_global_merge_preserves_airport_and_application_settings(self):
        overlay=global_merge(base_profile())
        self.assertEqual(set(overlay),{'rules','proxy-groups','rule-providers'})
        airport={'proxies':[{'name':'台湾','type':'socks5','server':'127.0.0.1','port':9}],
                 'proxy-providers':{'original':{'type':'inline','payload':[]}},
                 'dns':{'enable':False},'tun':{'enable':False},'mixed-port':12345,
                 'rules':['MATCH,DIRECT'],'proxy-groups':[{'name':'airport-original'}]}
        merged=copy.deepcopy(airport)
        for key,value in overlay.items():
            if isinstance(value,dict):merged.setdefault(key,{}).update(value)
            else:merged[key]=copy.deepcopy(value)
        for key in ['proxies','proxy-providers','dns','tun','mixed-port']:
            self.assertEqual(merged[key],airport[key])
        names={g['name'] for g in merged['proxy-groups']}
        self.assertEqual(len(names),25)
        self.assertTrue(all(name.startswith('Jimmy · ') for name in names))
        self.assertNotIn('台湾',names)

    def test_merge_routes_and_provider_contents_follow_same_source(self):
        source=base_profile()
        before=copy.deepcopy(source);overlay=global_merge(source)
        self.assertEqual(source,before)
        reverse={'Jimmy · '+g['name']:g['name'] for g in source['proxy-groups']}
        restored=[]
        for rule in overlay['rules']:
            parts=rule.split(',');index=1 if parts[0]=='MATCH' else 2
            parts[index]=reverse.get(parts[index],parts[index]);restored.append(','.join(parts))
        self.assertEqual(restored,source['rules'])
        self.assertEqual(set(overlay['rule-providers']),set(source['rule-providers']))
        for name,provider in overlay['rule-providers'].items():
            self.assertEqual(provider['url'],source['rule-providers'][name]['url'])
            self.assertEqual(provider['interval'],86400)
            self.assertEqual(provider['proxy'],'Jimmy · 自动节点')
        for group in overlay['proxy-groups']:
            self.assertNotIn('use',group)
            if group.get('include-all'):self.assertEqual(group['empty-fallback'],'REJECT')
        groups={g['name']:g for g in overlay['proxy-groups']}
        self.assertEqual(groups['Jimmy · 总代理']['proxies'][0],'Jimmy · 最优速组')
        self.assertNotIn('Jimmy · GeminiClaude', groups)

    def test_merge_refuses_unknown_route_syntax(self):
        source=base_profile()
        source['rules'].append('AND,unknown,REJECT')
        with self.assertRaises(ValueError):global_merge(source)

    def test_full_remote_profile_has_all_structure_and_basic_maintained_ads(self):
        source=base_profile()
        full=yaml.safe_load(render()['config/clash-verge-auto.yaml'])
        overlay=global_merge(source)
        expected_groups=copy.deepcopy(overlay['proxy-groups'])
        from curated_pools import LEAF_MEMBERS, MANUAL_DEFAULT
        for group in expected_groups:
            if group['name'].removeprefix('Jimmy · ') in {*LEAF_MEMBERS, MANUAL_DEFAULT}:
                del group['include-all']
                group['use']=['机场']
        self.assertEqual(full['proxy-groups'][:-1],expected_groups)
        self.assertEqual(len(full['proxy-groups']),26)
        download=full['proxy-groups'][-1]
        self.assertEqual(download['type'],'fallback')
        self.assertFalse(download['lazy'])
        self.assertEqual(download['use'],['机场'])
        self.assertNotIn('proxies',download)
        self.assertEqual(len(full['rule-providers']),36)
        removed={'广告路径例外','App广告域名','手机广告补充'}
        expected=[r for r in overlay['rules'] if not (r.startswith('RULE-SET,') and r.split(',')[1] in removed)]
        self.assertEqual(full['rules'],expected)
        self.assertNotIn('http',full);self.assertNotIn('script-providers',full)
        self.assertTrue(full['rule-providers']['基础广告']['url'].endswith('/meta/geo/geosite/category-ads.yaml'))
        self.assertEqual(full['proxy-providers']['机场']['proxy'],'Jimmy · 订阅更新')
        self.assertEqual(full['proxy-providers']['机场']['header'],{'User-Agent':['clash-verge/v2.5.8']})
        self.assertEqual(full['proxy-providers']['机场']['interval'],21600)
        health=full['proxy-providers']['机场']['health-check']
        self.assertTrue(health['enable'])
        self.assertFalse(health['lazy'])
        self.assertEqual(health['interval'],60)
        self.assertEqual(health['timeout'],5000)
        self.assertEqual(health['expected-status'],204)
        self.assertEqual(full['proxy-providers']['机场']['url'],'https://example.invalid/REPLACE_ON_DEVICE')

    def test_automatic_pool_ui_guard_and_explicit_manual_entry(self):
        full=yaml.safe_load(render()['config/clash-verge-auto.yaml'])
        pools=[g for g in full['proxy-groups'] if g['type']=='url-test']
        from curated_pools import LEAF_MEMBERS, AI_REGIONS, MANUAL_DEFAULT
        from service_health import ENDPOINTS
        self.assertEqual(len(pools), 10)
        pools.extend(g for g in full['proxy-groups'] if g['name'].removeprefix('Jimmy · ') in AI_REGIONS)
        self.assertEqual(len(pools),13)
        for group in pools:
            name = group['name'].removeprefix('Jimmy · ')
            self.assertEqual(group['hidden'], name not in ('AI组','TikTok'))
            if name in {*LEAF_MEMBERS, MANUAL_DEFAULT}:
                self.assertEqual(group['use'], ['机场'])
                self.assertEqual(group['empty-fallback'], 'REJECT')
                self.assertEqual(group['interval'], 60)
            else:
                self.assertTrue(group['include-all'])
            if name in AI_REGIONS:
                self.assertEqual(group['type'],'fallback')
                self.assertNotIn('tolerance',group)
            else:
                self.assertEqual(group['tolerance'],50)
            self.assertEqual(group['expected-status'], 200 if name in ENDPOINTS else 204)
            self.assertEqual(group['url'], ENDPOINTS.get(name, 'https://www.gstatic.com/generate_204'))
        for g in full['proxy-groups']:
            if g['type']!='select':continue
            if g['name'] in {'Jimmy · 手动节点','Jimmy · 总代理'}:self.assertTrue(g['include-all'])
            else:
                self.assertFalse(g.get('include-all',False));self.assertNotIn('use',g)
        groups={g['name']:g for g in full['proxy-groups']}
        for name in ('Adobe','总代理'):
            self.assertIn('Jimmy · 手动节点',groups['Jimmy · '+name]['proxies'])

    def test_new_remote_structure_is_not_frozen_in_local_private_merge(self):
        source=base_profile()
        private={'proxy-providers':{'机场':{'url':'https://airport.example.invalid/private'}},'dns':{'enable':False}}
        # Simulate a later published structural revision, including a new group/provider/order.
        source['proxy-groups'].append({'name':'新增测试组','type':'select','proxies':['美国']})
        source['rule-providers']['新增测试集']=copy.deepcopy(source['rule-providers']['海外AI'])
        source['rules'].insert(0,'RULE-SET,新增测试集,新增测试组')
        updated=remote_profile(source)
        updated['proxy-providers']['机场'].update(private['proxy-providers']['机场'])
        updated['dns'].update(private['dns'])
        self.assertEqual(updated['rules'][0],'RULE-SET,新增测试集,Jimmy · 新增测试组')
        self.assertIn('Jimmy · 新增测试组',{g['name'] for g in updated['proxy-groups']})
        self.assertEqual(updated['proxy-providers']['机场']['url'],private['proxy-providers']['机场']['url'])
        self.assertFalse(updated['dns']['enable'])

    def test_remote_profile_keeps_social_functional_routes_ahead_of_basic_ads(self):
        from validate import route
        config=yaml.safe_load(render()['config/clash-verge-auto.yaml'])
        for host in ['ttcdn-us.com','ttlivecdn.com','ttoverseaus.net','ttwstatic.com',
                     'roovza-launches.appsflyersdk.com','roovza.inapps.appsflyersdk.com',
                     'roovza.launches.appsflyersdk.com','roovza.skadsdk.appsflyersdk.com',
                     'www.instagram.com','help.x.com','www.facebook.com','discord.com','web.whatsapp.com']:
            self.assertEqual(route(config,host,country='CN'),'Jimmy · TikTok',host)
        self.assertEqual(route(config,'analytics.tiktok.com'),'Jimmy · 广告拦截')
        self.assertEqual(route(config,'github.com'),'Jimmy · AI组')

if __name__ == '__main__':
    unittest.main()
