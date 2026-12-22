"""Private builder regressions using public dummy nodes only."""
import copy
import os
from pathlib import Path
import stat
import sys
import tempfile
import unittest

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from build_private_config import AUTO_POOLS, CURATED, PROBE_SETTINGS, BuildError, compose, render, verify, write_private
from curated_pools import AI, AI_REGIONS
from validate import ROOT, load


class PrivateConfigChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from build_private_config import offline_template
        cls.template = offline_template(load('config/stash.yaml'))
        cls.source = load('examples/provider-simulated.yaml')
        extra = copy.deepcopy(cls.source['proxies'][0])
        extra['name'] = '未收录的远方线路'
        cls.source['proxies'].append(extra)
        metadata = copy.deepcopy(extra)
        metadata['name'] = '剩余流量：1024.5 GB'
        cls.source['proxies'].append(metadata)

    def test_nodes_retained_and_old_settings_removed(self):
        source = copy.deepcopy(self.source)
        source.update({'dns': {'nameserver': ['tls://dot.pub']},
                       'external-controller': '0.0.0.0:9090',
                       'rules': ['MATCH,DIRECT'], 'http': {'mitm': ['*']}})
        before = copy.deepcopy(source)
        config, report = compose(source)
        self.assertEqual(source, before)
        self.assertEqual(config['proxies'], source['proxies'][:3])
        self.assertEqual(report['metadata_entries_excluded'], 1)
        for key, value in self.template['dns'].items():
            if key != 'nameserver-policy':
                self.assertEqual(config['dns'][key], value, key)
        policy = config['dns']['nameserver-policy']
        self.assertFalse(any(key.startswith('rule-set:') for key in policy))
        self.assertEqual(policy['+.deepseek.com'], self.template['dns']['nameserver-policy']['rule-set:国内AI'])
        self.assertEqual(policy['+.openai.com'], self.template['dns']['nameserver-policy']['+.openai.com'])
        self.assertNotIn('external-controller', config)
        self.assertNotIn('proxy-providers', config)
        self.assertFalse(any(r.endswith(',规则下载') for r in config['rules']))
        self.assertEqual(config.get('http'), self.template.get('http'))
        self.assertEqual(report['inline_scripts'], 0)
        self.assertEqual(report['remote_scripts'], 13)
        for provider in config['script-providers'].values():
            self.assertEqual(set(provider), {'url', 'interval'})
            self.assertTrue(provider['url'])

    def test_region_and_complement_and_neutral_defaults(self):
        config, report = compose(self.source)
        groups = {g['name']: g for g in config['proxy-groups']}
        self.assertEqual(groups['香港'], {'name': '香港', 'type': 'select', 'proxies': ['REJECT'], 'hidden': True})
        self.assertEqual(groups['美国']['proxies'], [self.source['proxies'][0]['name'], 'REJECT'])
        self.assertEqual(groups['其他地区']['proxies'], ['未收录的远方线路', 'REJECT'])
        self.assertEqual(len(groups['自动节点']['proxies']), 4)
        self.assertEqual(groups['总代理']['proxies'][0], '最优速组')
        self.assertNotIn('海外AI', groups)
        self.assertEqual(groups['TikTok']['proxies'], ['AI组','自动节点','日本','台湾','香港','新加坡','欧洲'])
        self.assertNotIn('GPT 服务优选', groups)
        self.assertNotIn('TikTok 服务检测组', groups)
        self.assertEqual(groups['Apple']['proxies'][0], 'DIRECT')
        self.assertFalse(report['subscription_auto_update'])
        self.assertFalse(report['native_stash_tested'])
        self.assertFalse(report['connectivity_tested'])
        self.assertNotIn('全部节点', groups)
        self.assertNotIn('OpenAI', groups)
        for group in groups.values():
            self.assertNotIn('filter', group)
            self.assertNotIn('use', group)
            self.assertNotIn('全部节点', group['proxies'])
            self.assertNotIn('OpenAI', group['proxies'])

    def test_all_seven_nonempty_pools_use_url_test_and_manual_stays_select(self):
        source = copy.deepcopy(self.source)
        for name in dict.fromkeys(('HKG02', '新加坡 SG 02', '台湾 TW 02','日本 A', *(names[0] for names in CURATED.values()))):
            node = copy.deepcopy(source['proxies'][0])
            node['name'] = name
            source['proxies'].append(node)
        config, _ = compose(source)
        groups = {g['name']: g for g in config['proxy-groups']}
        for name in AUTO_POOLS:
            with self.subTest(pool=name):
                group = groups[name]
                self.assertEqual(group['type'], 'url-test')
                self.assertGreater(len(group['proxies']), 1)
                self.assertEqual({key: group[key] for key in PROBE_SETTINGS}, dict(PROBE_SETTINGS, interval=180 if name in CURATED else 1800))
        self.assertEqual(groups['手动节点']['type'], 'select')
        self.assertEqual(groups['手动节点']['proxies'], groups['自动节点']['proxies'][:-1])
        for name, policy in {'Netflix':'美国', 'YouTube':'最优速组', 'Telegram':'最优速组', '未匹配流量':'DIRECT'}.items():
            self.assertEqual(groups[name]['proxies'][0], policy)

    def test_empty_other_region_has_only_reject_and_no_probe_settings(self):
        source = load('examples/provider-simulated.yaml')
        config, _ = compose(source)
        group = next(g for g in config['proxy-groups'] if g['name'] == '其他地区')
        self.assertEqual(group, {'name': '其他地区', 'type': 'select', 'proxies': ['REJECT'], 'hidden': True})

    def test_empty_pools_strip_legacy_probe_settings(self):
        template = copy.deepcopy(self.template)
        for group in template['proxy-groups']:
            if group['name'] in {'香港', '其他地区'}:
                group.update({'tolerance': 50, 'lazy': True})
        config, _ = compose(load('examples/provider-simulated.yaml'), template=template)
        groups = {g['name']: g for g in config['proxy-groups']}
        for name in ('香港', '其他地区'):
            self.assertEqual(groups[name], {'name': name, 'type': 'select', 'proxies': ['REJECT'], 'hidden': True})

    def test_country_pools_cannot_fall_back_to_other_nodes_or_direct(self):
        config, _ = compose(self.source)
        # Structural boundary only: native Stash decides how a failed url-test
        # pool behaves. The export supplies neither a different country nor
        # DIRECT as an escape route; this is not a simulated connectivity test.
        for forbidden in ('DIRECT', '自动节点', self.source['proxies'][1]['name']):
            broken = copy.deepcopy(config)
            group = next(g for g in broken['proxy-groups'] if g['name'] == '美国')
            group['proxies'].insert(0, forbidden)
            with self.subTest(forbidden=forbidden), self.assertRaises(BuildError):
                verify(broken, self.template, config['proxies'])

    def test_probe_settings_and_service_defaults_are_validated(self):
        config, _ = compose(self.source)
        for name, key, value in (('自动节点', 'type', 'select'), ('美国', 'tolerance', 75),
                                 ('其他地区', 'interval', 60), ('香港', 'tolerance', 0),
                                 ('AI组', 'proxies', ['总代理', '美国']),
                                 ('Apple', 'proxies', ['总代理', 'DIRECT'])):
            broken = copy.deepcopy(config)
            next(g for g in broken['proxy-groups'] if g['name'] == name)[key] = value
            with self.subTest(group=name, field=key), self.assertRaises(BuildError):
                verify(broken, self.template, config['proxies'])

    def test_reality_vision_and_unknown_fields_unchanged(self):
        source = copy.deepcopy(self.source)
        node = source['proxies'][1]
        node.update({'flow': 'xtls-rprx-vision', 'client-fingerprint': 'chrome',
                     'reality-opts': {'public-key': 'EXAMPLE_NOT_A_SECRET', 'short-id': 'abcd'},
                     'extra-field': {'nested': ['untouched']}})
        config, _ = compose(source)
        self.assertEqual(config['proxies'][1], node)
        self.assertEqual(yaml.safe_load(render(config)), config)

    def test_name_conflicts_aliased_without_connection_changes(self):
        for bad_name in ('总代理', 'REJECT', '美国', '自动节点', 'AI组', 'AI Top12', '亚洲后备'):
            source = copy.deepcopy(self.source)
            source['proxies'][0]['name'] = bad_name
            config, report = compose(source)
            actual = config['proxies'][0]
            self.assertEqual(actual['name'], '节点 · ' + bad_name)
            self.assertEqual({k: v for k, v in actual.items() if k != 'name'},
                             {k: v for k, v in source['proxies'][0].items() if k != 'name'})
            self.assertEqual(report['display_names_aliased_for_conflict'], 1)
        source = copy.deepcopy(self.source)
        source['proxies'][0]['name'] = self.source['proxies'][1]['name']
        with self.assertRaises(BuildError):
            compose(source)

    def test_bad_nodes_fail_without_values(self):
        for update in ({'skip-cert-verify': True}, {'dialer-proxy': 'removed-source-group'},
                       {'underlying-proxy': 'removed-source-group'}, {'type': 'unreviewed'}, {'port': 0}):
            source = copy.deepcopy(self.source)
            source['proxies'][0].update(update)
            with self.assertRaises(BuildError):
                compose(source)

    def test_broken_reference_and_cycle_detected(self):
        config, _ = compose(self.source)
        broken = copy.deepcopy(config)
        broken['proxy-groups'][0]['proxies'].append('undefined')
        with self.assertRaises(BuildError):
            verify(broken, self.template, config['proxies'])
        broken = copy.deepcopy(config)
        next(g for g in broken['proxy-groups'] if g['name'] == '自动节点')['proxies'].append('总代理')
        with self.assertRaises(BuildError):
            verify(broken, self.template, config['proxies'])

    def test_curated_membership(self):
        source = copy.deepcopy(self.source)
        for name in ('SG01', 'TW01', '香港01', 'JP-US-TW', '新加坡 A', '台湾 E', '台湾 D',
                     '日本 A', '美国 D', 'HKG A', '台湾 B', 'HKG I'):
            node = copy.deepcopy(source['proxies'][0])
            node['name'] = name
            source['proxies'].append(node)
        config, _ = compose(source)
        groups = {g['name']: g for g in config['proxy-groups']}
        self.assertEqual(groups['AI组']['type'], 'select')
        self.assertEqual(groups['AI组']['proxies'], ['AI Top12', '自动节点'])
        self.assertEqual(groups['AI Top12']['type'], 'fallback')
        self.assertEqual(groups['AI Top12']['proxies'], ['亚洲后备'])
        self.assertEqual(groups['亚洲后备']['proxies'], ['台湾 B', '台湾 D', '日本 A', 'REJECT'])
        self.assertIn('香港01', groups['自动节点']['proxies'])
        self.assertNotIn('手动默认 · HKG A', groups)
        self.assertNotIn('GeminiClaude', groups)
        self.assertEqual(groups['最优速组']['proxies'], ['HKG I', 'REJECT'])
        self.assertNotIn('SG01', groups['AI组']['proxies'])
        self.assertIn('SG01', groups['新加坡']['proxies'])
        self.assertNotIn('香港01', groups['AI组']['proxies'])
        for group in self.template['proxy-groups']:
            if group['type'] == 'select' and group['name'] not in {'手动节点', 'AI组', 'GPT 服务优选','TikTok 服务检测组'}:
                self.assertIn('AI组', groups[group['name']]['proxies'])
        for forbidden in ('SG01', '香港01', 'DIRECT', 'AI组', '日本'):
            broken = copy.deepcopy(config)
            next(g for g in broken['proxy-groups'] if g['name']=='AI组')['proxies'].insert(0, forbidden)
            with self.subTest(forbidden=forbidden), self.assertRaises(BuildError):
                verify(broken, self.template, config['proxies'])

    def test_ai_top12_exact_names_and_explicit_emergency_selection(self):
        candidates = ['HKG A', '香港01', '美国 B 备用', *reversed(AI)]
        source = {'proxies': [dict(self.source['proxies'][0], name=name) for name in candidates]}
        config, _ = compose(source)
        groups = {g['name']: g for g in config['proxy-groups']}
        self.assertEqual(len(AI), 12)
        self.assertEqual(groups['AI Top12']['proxies'], ['美国优先', '欧洲后备', '亚洲后备'])
        self.assertEqual(groups['AI Top12']['type'], 'fallback')
        self.assertTrue(groups['AI Top12']['hidden'])
        self.assertEqual(groups['AI Top12']['interval'], 180)
        for region, members in AI_REGIONS.items():
            self.assertEqual(groups[region]['proxies'], [*members, 'REJECT'])
            self.assertEqual(groups[region]['type'], 'url-test')
            self.assertTrue(groups[region]['hidden'])
            self.assertEqual(groups[region]['tolerance'], 200)
        self.assertEqual(groups['自动节点']['proxies'], [*candidates, 'REJECT'])
        for name, key, value in (('AI组', 'type', 'fallback'),
                                 ('AI组', 'proxies', ['自动节点', 'AI Top12']),
                                 ('AI Top12', 'proxies', ['亚洲后备', '美国优先', '欧洲后备']),
                                 ('AI Top12', 'proxies', ['美国优先', '自动节点']),
                                 ('美国优先', 'proxies', [*AI_REGIONS['美国优先'], 'HKG A', 'REJECT'])):
            broken = copy.deepcopy(config)
            next(g for g in broken['proxy-groups'] if g['name'] == name)[key] = value
            with self.subTest(group=name, field=key), self.assertRaises(BuildError):
                verify(broken, self.template, config['proxies'])

    def test_ai_top12_skips_empty_region_between_available_regions(self):
        candidates = ['日本 A', '美国 I', '香港01']
        source = {'proxies': [dict(self.source['proxies'][0], name=name) for name in candidates]}
        config, _ = compose(source)
        groups = {g['name']: g for g in config['proxy-groups']}
        self.assertEqual(groups['AI Top12']['proxies'], ['美国优先', '亚洲后备'])
        self.assertEqual(groups['美国优先']['proxies'], ['美国 I', 'REJECT'])
        self.assertEqual(groups['亚洲后备']['proxies'], ['日本 A', 'REJECT'])
        self.assertEqual(groups['自动节点']['proxies'], [*candidates, 'REJECT'])

    def test_empty_ai_top12_rejects_but_manual_emergency_remains_available(self):
        node = copy.deepcopy(self.source['proxies'][0])
        node['name'] = '香港01'
        config, _ = compose({'proxies':[node]})
        groups = {g['name']:g for g in config['proxy-groups']}
        self.assertEqual(groups['AI组']['type'], 'select')
        self.assertEqual(groups['AI组']['proxies'], ['AI Top12', '自动节点'])
        self.assertEqual(groups['AI Top12'], {'name': 'AI Top12', 'type': 'select',
                                              'proxies': ['REJECT'], 'hidden': True})
        self.assertEqual(groups['自动节点']['type'], 'url-test')
        self.assertEqual(groups['自动节点']['proxies'], ['香港01', 'REJECT'])
        self.assertNotIn('手动默认 · HKG A', groups)
        self.assertNotIn('海外AI', groups)

    def test_private_output_permissions_and_repository_guard(self):
        with self.assertRaises(BuildError):
            write_private(ROOT / 'dist/should-not-write.yaml', 'no private content')
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / 'config.yaml'
            output.write_text('old content')
            os.chmod(output, 0o644)
            write_private(output, 'new content')
            self.assertEqual(output.read_text(), 'new content')
            if os.name != 'nt':
                self.assertEqual(stat.S_IMODE(output.stat().st_mode), 0o600)
            else:
                # Windows uses ACLs; POSIX owner-only bits are not an ACL test.
                self.assertTrue(os.access(output, os.R_OK | os.W_OK))
            (Path(directory) / '.git').mkdir()
            (Path(directory) / '.git/HEAD').write_text('ref: refs/heads/main\n')
            with self.assertRaises(BuildError):
                write_private(output, 'blocked')


if __name__ == '__main__':
    unittest.main()
