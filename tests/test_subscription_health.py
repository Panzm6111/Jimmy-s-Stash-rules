"""Fault injection for monitoring, domestic/TikTok conflict and comment exclusions."""
import copy,json,sys,tempfile,unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import yaml
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'tools'))
import verify_subscriptions as h
import app_route_audit as a
import validate as v


class HealthChecks(unittest.TestCase):
    def test_reviewed_domain_ads_both_clients_and_clock_order(self):
        expected = set(v.load('rules/app-ads.yaml')['payload'])
        self.assertEqual(len(expected), 38)
        for file, prefix in [('stash.yaml', ''), ('clash-verge-auto.yaml', 'Jimmy · ')]:
            cfg = v.load('config/' + file)
            sets = v.provider_rules(cfg)
            self.assertEqual(set(sets['App广告域名']), expected)
            for item in expected:
                kind, host = item.split(',')
                self.assertEqual(kind, 'DOMAIN')
                self.assertNotIn(host, cfg.get('http', {}).get('mitm', []))
                self.assertEqual(a.decision(cfg, sets, host)[:2], (prefix+'广告拦截', 'App广告域名'), host)
                self.assertFalse(v.matches(item, 'www.'+host))
                self.assertFalse(v.matches(item, host+'.example.invalid'))
            self.assertEqual(v.route(cfg, 'sdk.beizi.biz', country='CN'), prefix+'广告拦截')
            self.assertEqual(v.route(cfg, 'mores.toponad.com', country='CN'), prefix+'广告拦截')
            self.assertEqual(v.route(cfg, 'optimus-ads-ykx.amap.com', address='192.168.0.5'), 'DIRECT')
            self.assertEqual(a.decision(cfg, sets, 'time.apple.com')[0], prefix+'Apple')
            self.assertEqual(a.decision(cfg, sets, 'time.nist.gov')[:2], ('DIRECT', '网络校时'))
            sets['网络校时'] = []
            for host in ('0.asia.pool.ntp.org', 'ntp.nasa.gov'):
                self.assertEqual(a.decision(cfg, sets, host)[0], 'DIRECT')
            self.assertNotEqual(a.decision(cfg, sets, 'pool.ntp.org.example.invalid')[0], 'DIRECT')
            self.assertNotEqual(a.decision(cfg, sets, 'www.nasa.gov')[0], 'DIRECT')
            self.assertFalse(any(rule.startswith(('DST-PORT,123,','NETWORK,UDP,')) for rule in cfg['rules']))

    def test_sukka_ai_conversion_and_empty_cache_keep_exact_scope(self):
        from cloud_update import convert
        raw=(b'DOMAIN-SUFFIX,openai.com\nDOMAIN-KEYWORD,openai\n'
             b'DOMAIN-KEYWORD,alkalimakersuite-pa.clients6.google.com\n')
        kept,omitted=convert(raw,'sukka_ai_text')
        self.assertEqual(kept,['DOMAIN-SUFFIX,openai.com'])
        self.assertEqual(len(omitted),2)
        self.assertEqual(len(convert(raw,'classical_text')[0]),3)
        with self.assertRaises(ValueError):
            convert(raw+b'DOMAIN-KEYWORD,newai\n','sukka_ai_text')
        for filename,prefix in [('stash',''),('clash-verge-auto','Jimmy · ')]:
            cfg=v.load('config/'+filename+'.yaml')
            for sets in (v.provider_rules(cfg),{name:[] for name in cfg['rule-providers']}):
                for host in ('openai-hub.com','openai.wf','openailab.com','not-openai.example',
                             'alkalimakersuite-pa.clients6.google.com.example'):
                    self.assertNotEqual(a.decision(cfg,sets,host)[0],prefix+'AI组',host)
                for host in ('api.openai.com','cdn.openaimerge.com','example.openai.azure.com',
                             'alkalimakersuite-pa.clients6.google.com',
                             'webchannel-alkalimakersuite-pa.clients6.google.com'):
                    self.assertEqual(a.decision(cfg,sets,host)[0],prefix+'AI组',host)
                    self.assertTrue(any(k==host or k.startswith('+.') and host.endswith(k[1:])
                                        for k in cfg['dns']['nameserver-policy']),host)

    def test_unavailable_source_cannot_pass_via_snapshot(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            part=dict(name='fixture',url='https://raw.githubusercontent.com/fixture/rules/main/a.yaml',
                      behavior='classical',snapshot='snapshot.yaml')
            def unavailable(_):
                raise TimeoutError()
            with patch.object(h,'direct_parts',return_value=[part]), \
                    patch.object(a,'audit_profiles',return_value={'ok':True,'passed':5}) as audit, \
                    patch.object(h,'os',SimpleNamespace(environ={})):
                report=h.run(root,unavailable)
            audit.assert_called_once_with(root)
            self.assertFalse(report['ok'])
            self.assertFalse(report['app_routes']['ok'])
            self.assertTrue(report['offline_diagnostic']['ok'])
            self.assertEqual(json.loads((root/'.local/direct-source-check.json').read_text()),[])

    def test_native_sources_require_a_complete_healthy_set(self):
        from validate_direct_native import live_sources
        good=[dict(url=x['url'],health='ok',status=200) for x in h.direct_parts()]
        self.assertEqual(len(live_sources(good)),len(good))
        for wrong in (good[1:],good+good[:1],good[1:]+[dict(good[0],health='review_required')]):
            with self.assertRaises(ValueError):
                live_sources(wrong)

    def test_config_stamp_tracks_rule_order_and_published_content(self):
        from config_helpers import config_stamp
        self.assertEqual(config_stamp({'a':1,'b':2}),config_stamp({'b':2,'a':1}))
        self.assertNotEqual(config_stamp({'rules':['a','b']}),config_stamp({'rules':['b','a']}))
        for path in (ROOT/'config').glob('*.yaml'):
            raw=path.read_text('utf-8')
            self.assertIn(config_stamp(yaml.safe_load(raw)),raw)

    def test_health_run_reports_overlap_drift_after_loading_source(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            payload = yaml.safe_dump({'payload': ['DOMAIN-SUFFIX,example.invalid']}).encode()
            (root/'snapshot.yaml').write_bytes(payload)
            part = dict(name='fixture', url='https://raw.githubusercontent.com/fixture/rules/main/a.yaml',
                        behavior='classical', snapshot='snapshot.yaml')
            overlap = {'ok':False, 'actual':[], 'expected':['DOMAIN-SUFFIX,example.invalid,TikTok']}
            routes = {'ok':False, 'profiles':[{'profile':'Stash', 'tiktok_douyin_overlap':overlap,
                                              'ai_sources':{'ok':True,'destinations':1,'failures':[]}}]}
            # Restoring all of os.environ via patch.dict drops empty Git
            # configuration values from child processes on Windows.
            with patch.object(h,'direct_parts',return_value=[part]), patch.object(a,'audit_profiles',return_value=routes), \
                    patch.object(h,'os',SimpleNamespace(environ={})):
                report = h.run(root, lambda _:payload)
            self.assertEqual(report['sources'][0]['health'], 'ok')
            self.assertFalse(report['ok'])
            self.assertIn('TikTok / Douyin overlap changed', (root/'.local/direct-source-health.md').read_text())

    def test_invalid_empty_duplicate_and_unreviewed_formats_rejected(self):
        for data in [b'payload: []',b'<html>failure</html>',b'payload: [1]',
                     b'payload: []\npayload: []',b'payload: ["MATCH,DIRECT"]']:
            for behavior in ('domain','classical'):
                with self.assertRaises((ValueError,h.m.MaintenanceError)):
                    h.parsed_rules(data,behavior)

    def test_failure_and_large_removal_reported_without_exception_contents(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);rules=['DOMAIN,api'+str(n)+'.example.invalid' for n in range(20)]
            (root/'snapshot.yaml').write_text(yaml.safe_dump({'payload':rules}))
            part=dict(name='fixture',url='https://raw.githubusercontent.com/fixture/rules/main/a.yaml',behavior='classical',snapshot='snapshot.yaml')
            good=h.check(part,root,lambda _:yaml.safe_dump({'payload':rules}).encode())
            self.assertEqual(good['health'],'ok');self.assertEqual(good['delta']['added'],0)
            reduced=h.check(part,root,lambda _:yaml.safe_dump({'payload':rules[:2]}).encode())
            self.assertEqual(reduced['health'],'review_required')
            def fail(_):raise OSError('DO-NOT-ECHO-response-body')
            error=h.check(part,root,fail)
            self.assertEqual(error['health'],'error');self.assertNotIn('cached_file',error)
            self.assertNotIn('DO-NOT-ECHO',json.dumps(error))

    def test_complete_app_route_and_comment_samples(self):
        report=a.audit_profiles()
        self.assertTrue(report['ok'],[x for p in report['profiles'] for x in p['results'] if not x['ok']])
        for profile in report['profiles']:
            guard = profile['domestic_protection']
            self.assertTrue(guard['ok'], guard['failures'])
            self.assertGreaterEqual(guard['checks'], 16)

    def test_domestic_protection_survives_cold_cache_and_does_not_broaden(self):
        sensitive = ('push2.eastmoney.com', 'mobappconfig.securities.eastmoney.com',
                     'm.1234567.com.cn', 'bdstatic.eastmoney.com', 'jywg.18.cn',
                     'emcharts.dftzj.com', 'marketing.dfcfs.com', 'api.bilibili.com',
                     'edith.xiaohongshu.com', 'www.douyin.com', 'api.weixin.qq.com',
                     'open.weixin.qq.com', 'mobilegw.alipay.com', 'ebsnew.boc.cn')
        for filename, prefix in [('stash', ''), ('clash-verge-auto', 'Jimmy · ')]:
            cfg = v.load('config/' + filename + '.yaml')
            sets = {name: [] for name in cfg['rule-providers']}
            sets['基础广告'] = ['DOMAIN,' + host for host in sensitive]
            sets['通用代理'] = sets['基础广告'][:]
            for host in sensitive:
                self.assertEqual(a.decision(cfg, sets, host)[:2], ('DIRECT', 'inline'), host)
            for host in ('eastmoney.com.example.invalid', 'not18.cn', 'other.dftzj.com',
                         'other.dfcfs.com', 'other.weixin.qq.com', 'other.alipay.com',
                         'test.mobilegw.alipay.com', 'new.example.cn'):
                self.assertEqual(a.decision(cfg, sets, host)[0], prefix + '未匹配流量', host)
            self.assertEqual(a.decision(cfg, sets, 'aweme.snssdk.com')[0], prefix + 'TikTok')
            self.assertEqual(a.decision(cfg, sets, 'login.live.com')[0], prefix + 'AI组')
            # Explicit ad-only rules still take priority over domestic fallbacks.
            sets['TikTok广告'] = ['DOMAIN,ads.eastmoney.com']
            self.assertEqual(a.decision(cfg, sets, 'ads.eastmoney.com')[0], prefix + '广告拦截')
            if not prefix:
                sets['App广告域名'] = ['DOMAIN,ad123.eastmoney.com']
                self.assertEqual(a.decision(cfg, sets, 'ad123.eastmoney.com')[0], '广告拦截')

    def test_withdrawal_and_unintended_decryption_are_detectable_despite_direct_route(self):
        cfg = v.load('config/stash.yaml')
        sets = v.provider_rules(cfg)
        sets['东方财富直连'].remove('DOMAIN-SUFFIX,eastmoney.com')
        cfg['http']['mitm'].append('push2.eastmoney.com')
        self.assertEqual(a.decision(cfg, sets, 'push2.eastmoney.com')[0], 'DIRECT')
        report = a.audit_domestic_protection(cfg, sets)
        self.assertFalse(report['ok'])
        self.assertEqual({x['error'] for x in report['failures']},
                         {'upstream coverage withdrawn', 'unexpected MITM'})
        case = dict(app='东方财富', surface='quotes', url='https://push2.eastmoney.com/',
                    policy='DIRECT', stash_mitm=False, unmodified_http=True)
        result = a.audit(cfg, sets, [case])[0]
        self.assertTrue(result['mitm'])
        self.assertFalse(result['http_handlers'])
        self.assertFalse(result['ok'])

    def test_guard_detects_domestic_capture_and_overbroad_comment_rewrite(self):
        config=v.load('config/stash.yaml');sets=v.provider_rules(config)
        cases=json.loads((ROOT/'tests/fixtures/app-routes.json').read_text(encoding='utf-8'))['cases']
        broken=copy.deepcopy(config)
        broken['rules'].remove('DOMAIN-SUFFIX,snssdk.com,TikTok')
        failures=[x for x in a.audit(broken,sets,cases) if not x['ok']]
        self.assertTrue(any(x['host']=='aweme.snssdk.com' for x in failures))
        broken=copy.deepcopy(config)
        broken['rules'].insert(0,'RULE-SET,TikTok,TikTok')
        failures=[x for x in a.audit(broken,sets,cases) if not x['ok']]
        self.assertTrue(any(x['host']=='tiktok.fixture.douyin.com' for x in failures))
        broken=copy.deepcopy(config)
        broken['http']['url-rewrite'].append(r'^https://edith\.xiaohongshu\.com/ - reject-dict')
        self.assertTrue(any(x['http_handlers'] for x in a.audit(broken,sets,cases)))

    def test_live_ai_audit_detects_an_unlisted_new_subdomain_stolen_by_another_provider(self):
        config = v.load('config/stash.yaml')
        sets = v.provider_rules(config)
        sets['国内AI'].append('DOMAIN-SUFFIX,new-ai.fixture.invalid')
        config['rules'].insert(0, 'DOMAIN,fixture.new-ai.fixture.invalid,DIRECT')
        report = a.audit_ai_sources(config, sets, '')
        self.assertFalse(report['ok'])
        self.assertTrue(any(row.get('destination') == 'fixture.new-ai.fixture.invalid'
                            for row in report['failures']))

    def test_overlap_only_promotes_explicit_shared_domain_coverage(self):
        tiktok=['DOMAIN-SUFFIX,shared.test','DOMAIN,exact.test','DOMAIN,a.one.test',
                'DOMAIN-SUFFIX,video.two.test','DOMAIN-KEYWORD,tiktok','DOMAIN-SUFFIX,near.test']
        douyin=['DOMAIN-SUFFIX,shared.test','DOMAIN,child.shared.test','DOMAIN-SUFFIX,exact.test',
                'DOMAIN-SUFFIX,one.test','DOMAIN,p.video.two.test','DOMAIN,tiktok.douyin.test',
                'DOMAIN-SUFFIX,notnear.test']
        self.assertEqual(a.tiktok_douyin_overlap(tiktok,douyin),
                         ['DOMAIN,a.one.test','DOMAIN,exact.test','DOMAIN,p.video.two.test','DOMAIN-SUFFIX,shared.test'])

    def test_every_published_direct_source_is_monitored(self):
        monitored={x['url'] for x in h.direct_parts()}
        for filename in ['config/stash.yaml','config/clash-verge-auto.yaml']:
            config=v.load(filename)
            direct={p['url'] for p in config['rule-providers'].values() if 'Panzm6111/' not in p['url']}
            self.assertTrue(direct<=monitored)

    def test_domestic_routes_cannot_inherit_group_proxy(self):
        for filename,prefix in [('config/stash.yaml',''),('config/clash-verge-auto.yaml','Jimmy · ')]:
            config=v.load(filename)
            domestic=next(g for g in config['proxy-groups'] if g['name']==prefix+'国内直连')
            domestic['proxies']=[prefix+'ai','DIRECT']
            for host in ['cloud.tencent.com','console.cloud.tencent.com','api.tencentcloudapi.com','www.aliyun.com','www.huaweicloud.com','www.jd.com','www.bilibili.com','www.feishu.cn','pvp.qq.com','sgame.qq.com','dlied1.qq.com','msdk.qq.com','www.yuanshen.com']:
                self.assertEqual(v.route(config,host),'DIRECT',host)
            # Synthetic IP/country inputs, not claimed real game server addresses.
            for address in ['203.0.113.5','2001:db8::5']:
                self.assertEqual(v.route(config,address=address,country='CN'),'DIRECT')
                self.assertEqual(v.route(config,address=address,country='JP'),prefix+'未匹配流量')
            # Domain-specific foreign routes retain priority even with a CN IP.
            for host,policy in [('www.steampowered.com','总代理'),('api.openai.com','AI组'),('www.tiktok.com','TikTok')]:
                self.assertEqual(v.route(config,host,'203.0.113.5','CN'),prefix+policy)

    def test_mobile_supplement_cannot_capture_existing_app_and_comment_routes(self):
        from urllib.parse import urlsplit
        config=v.load('config/stash.yaml');sets=v.provider_rules(config)
        cases=json.loads((ROOT/'tests/fixtures/app-routes.json').read_text(encoding='utf-8'))['cases']
        # Fault injection: even if a future upstream mistakenly lists every
        # protected business host, the original route and HTTP handling win.
        # MATCH-only negative samples are intentionally eligible for new ads;
        # the protection contract covers all earlier routing decisions.
        protected=[case for case in cases if a.decision(config,sets,urlsplit(case['url']).hostname)[1]!='MATCH']
        sets['手机广告补充']=['DOMAIN,'+urlsplit(case['url']).hostname for case in protected]
        report=a.audit(config,sets,cases)
        self.assertTrue(all(x['ok'] for x in report))
        self.assertFalse(any(x['provider']=='手机广告补充' for x in report))
        broken=copy.deepcopy(config)
        broken['rules'].remove('RULE-SET,手机广告补充,广告拦截')
        broken['rules'].insert(0,'RULE-SET,手机广告补充,广告拦截')
        self.assertTrue(any(not x['ok'] for x in a.audit(broken,sets,cases)))

    def test_mobile_supplement_yields_to_china_ip_and_device_allowlist(self):
        config=v.load('config/stash.yaml');sets=v.provider_rules(config)
        host='fixture-mobile-ad.example.invalid'
        sets['手机广告补充']=['DOMAIN,'+host]
        with patch.object(v,'provider_rules',return_value=sets):
            self.assertEqual(v.route(config,host,country='JP'),'广告拦截')
            for address in ['203.0.113.5','2001:db8::5']:
                self.assertEqual(v.route(config,host,address,'CN'),'DIRECT')
            allowed=v.merge_model(config,{'rules':['DOMAIN,'+host+',DIRECT']})
            self.assertEqual(v.route(allowed,host,country='JP'),'DIRECT')
            self.assertEqual(v.route(config,'normal-mobile.example.invalid',country='JP'),'未匹配流量')

    def test_mobile_source_only_supplements_stash_and_keeps_exact_hosts(self):
        stash=v.load('config/stash.yaml');clash=v.load('config/clash-verge-auto.yaml')
        self.assertEqual(stash['rules'][-3:],['GEOIP,CN,DIRECT','RULE-SET,手机广告补充,广告拦截','MATCH,未匹配流量'])
        self.assertNotIn('手机广告补充',clash['rule-providers'])
        self.assertFalse(any('手机广告补充' in x for x in clash['rules']))
        provider=stash['rule-providers']['手机广告补充']
        self.assertTrue(provider['url'].endswith('/main/Filters/AWAvenue-Ads-Rule-Clash-Only.Ads.yaml'))
        self.assertEqual(provider['interval'],86400)
        self.assertEqual(provider['behavior'],'domain')
        # These are public upstream examples, not new runtime rules authored here.
        self.assertEqual(v.route(stash,'ad-splash.hktvmall.com',country='JP'),'广告拦截')
        self.assertEqual(v.route(stash,'child.ad-splash.hktvmall.com',country='JP'),'未匹配流量')


if __name__=='__main__':unittest.main()
