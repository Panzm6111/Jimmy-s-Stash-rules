"""Offline direct-source changes, including priority, cache integrity and scope."""
import hashlib
from pathlib import Path
import sys
import tempfile
import unittest

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
import route_delta as delta


class RouteDeltaTests(unittest.TestCase):
    def test_first_match_not_longest_suffix_and_no_provider_only_changes(self):
        rules = ['DOMAIN,login.example.org,AI', 'RULE-SET,ads,REJECT',
                 'RULE-SET,cn,DIRECT', 'RULE-SET,other,DIRECT',
                 'GEOIP,CN,DIRECT', 'MATCH,Unknown']
        before = {'ads': ['DOMAIN-KEYWORD,tracker'],
                  'cn': ['DOMAIN-SUFFIX,example.org', 'DOMAIN,moved.example.net'],
                  'other': []}
        after = {'ads': before['ads'] + ['DOMAIN,login.example.org', 'DOMAIN-SUFFIX,sub.example.org'],
                 'cn': before['cn'][:1] + ['DOMAIN,tracker.example.net', 'DOMAIN,notexample.org'],
                 'other': ['DOMAIN,moved.example.net', 'DOMAIN,sub.example.org']}
        result = delta.replay(rules, before, after)
        self.assertEqual(result['domains'], 5)
        self.assertEqual(result['changes'], [
            dict(host='notexample.org', before_provider='MATCH', before='Unknown',
                 after_provider='cn', after='DIRECT'),
            dict(host='sub.example.org', before_provider='cn', before='DIRECT',
                 after_provider='ads', after='REJECT')])

    def test_only_explicit_changed_domain_values_are_samples(self):
        rules = ['RULE-SET,cn,DIRECT', 'MATCH,Unknown']
        before = {'cn': ['DOMAIN-SUFFIX,example.org', 'IP-CIDR,192.0.2.0/24']}
        after = {'cn': ['DOMAIN,example.org', 'DOMAIN-KEYWORD,news']}
        self.assertEqual(delta.replay(rules, before, after), dict(domains=1, changed=0, changes=[]))
        self.assertEqual(delta.replay(rules, before, before)['domains'], 0)

    def test_four_profiles_read_one_verified_cache_and_reject_missing_or_mutated_data(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            for sub in ('config', 'rules', '.local/direct-sources'):
                (root / sub).mkdir(parents=True)
            path = '.local/direct-sources/fixture'
            raw = b'payload: ["+.new.example.org"]'
            (root / path).write_bytes(raw)
            (root / 'rules/cn.yaml').write_text('payload: ["DOMAIN,old.example.org"]')
            (root / 'rules/own.yaml').write_text('payload: ["DOMAIN,old.example.org"]')
            provider = dict(url='https://example.invalid/cn', behavior='domain')
            item = dict(**provider, cached_file=path, sha256=hashlib.sha256(raw).hexdigest(),
                        snapshot='rules/cn.yaml')
            for filename, prefix in delta.PROFILES:
                cfg = {'rule-providers': {'cn': provider, 'own': {'url': delta.RAW + 'rules/own.yaml'}},
                       'rules': ['RULE-SET,own,DIRECT', 'RULE-SET,cn,DIRECT', 'MATCH,' + prefix + 'Unknown']}
                (root / filename).write_text(yaml.safe_dump(cfg), encoding='utf-8')
            report = delta.audit_changes(root, [item])
            self.assertEqual(report['sources'], 1)
            url = provider['url']
            snapshot = {url: raw}
            self.assertEqual(report, delta.audit_changes(root, [item], verified_payloads=snapshot))
            for wrong in ({}, {url:b'changed'}, {url:path}, {**snapshot, 'unused':raw}):
                with self.assertRaises(ValueError):
                    delta.audit_changes(root, [item], verified_payloads=wrong)
            with self.assertRaisesRegex(ValueError, 'Unexpected direct source'):
                delta.audit_changes(root, [dict(item, cached_file='rules/cn.yaml')])
            self.assertEqual([p['changed'] for p in report['profiles']], [1, 1, 1, 1])
            self.assertEqual([p['changes'][0]['before'] for p in report['profiles']],
                             ['Unknown', 'Unknown'] * 2)
            with self.assertRaises(ValueError):
                delta.audit_changes(root, [])
            (root / path).write_bytes(b'payload: ["different.example.org"]')
            with self.assertRaisesRegex(ValueError, 'changed after verification'):
                delta.audit_changes(root, [item])
