import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import cloud_update
import openai_voice as voice
from maintain import write_json
from provider_sources import plan


def feed(prefixes, timestamp='2026-12-09T00:00:00+00:00'):
    return json.dumps({'creationTime': timestamp, 'prefixes': prefixes}).encode()


class VoiceRoutes(unittest.TestCase):
    def test_accepts_only_explicit_public_hosts_and_known_schema(self):
        good = feed([{'ipv4Prefix': '8.8.8.8/32'}, {'ipv6Prefix': '2606:4700:4700::1111/128'}])
        rules, body, metadata = voice.convert(good)
        self.assertEqual(yaml.safe_load(body)['payload'], rules)
        self.assertEqual(rules, ['IP-CIDR,8.8.8.8/32,no-resolve',
                                 'IP-CIDR6,2606:4700:4700::1111/128,no-resolve'])
        self.assertEqual(metadata['source_sha256'], hashlib.sha256(good).hexdigest())
        self.assertEqual(metadata['output_sha256'], hashlib.sha256(body.encode()).hexdigest())
        for bad in [b'', b' ' * (voice.MAX_BYTES + 1), b'{"prefixes":[],"prefixes":[]}',
                    feed([]), feed([{'ipv4Prefix': '8.8.8.0/24'}]), feed([{'ipv6Prefix': '8.8.8.8/32'}]),
                    feed([{'ipv4Prefix': '10.0.0.1/32'}]), feed([{'ipv4Prefix': '224.1.2.3/32'}]),
                    feed([{'ipv4Prefix': '8.8.8.8/32'}] * 2)]:
            with self.subTest(example=bad[:100]), self.assertRaises(ValueError):
                voice.convert(bad)

    def test_cloud_refresh_rejects_rollback_and_mass_changes_without_mutating_sources(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            spec = next(s for s in plan()['cloud_sources'] if s['format'] == 'openai_voice_json')
            manifest_path = root / voice.MANIFEST
            output_path = root / voice.OUTPUT
            for path in (manifest_path, output_path):
                path.parent.mkdir(parents=True)
            prefixes = [{'ipv4Prefix': f'8.8.8.{i}/32'} for i in range(1, 21)]
            _, body, metadata = voice.convert(feed(prefixes))
            output_path.write_bytes(body.encode())
            write_json(manifest_path, metadata)
            with patch.object(cloud_update, 'plan', return_value={'cloud_sources': [spec]}), \
                    patch.object(cloud_update.m, 'ensure_clean'), patch.object(cloud_update, 'git', return_value='a' * 40):
                def refresh(raw):
                    return cloud_update.refresh(root, voice_fetcher=lambda: raw)
                self.assertEqual(refresh(feed(prefixes[::-1]))['status'], 'no_changes')
                for bad in [feed(prefixes, timestamp='2026-12-08T00:00:00+00:00'), feed(prefixes[:2])]:
                    with self.assertRaises(ValueError):
                        refresh(bad)
                self.assertEqual(output_path.read_bytes(), body.encode())
                self.assertEqual(json.loads(manifest_path.read_bytes()), metadata)

    def test_checked_in_output_matches_official_source_receipt(self):
        metadata = json.loads((ROOT / voice.MANIFEST).read_bytes())
        output = (ROOT / voice.OUTPUT).read_bytes()
        self.assertEqual(metadata['url'], voice.SOURCE)
        self.assertEqual(metadata['output'], voice.OUTPUT)
        self.assertEqual(metadata['output_sha256'], hashlib.sha256(output).hexdigest())
        rules = yaml.safe_load(output)['payload']
        self.assertEqual(len(rules), metadata['retained'])
        prefixes = []
        for entry in rules:
            kind, cidr, flag = entry.split(',')
            self.assertEqual(flag, 'no-resolve')
            key = {'IP-CIDR': 'ipv4Prefix', 'IP-CIDR6': 'ipv6Prefix'}[kind]
            prefixes.append({key: cidr})
        self.assertEqual(voice.convert(feed(prefixes))[0], rules)


if __name__ == '__main__':
    unittest.main()
