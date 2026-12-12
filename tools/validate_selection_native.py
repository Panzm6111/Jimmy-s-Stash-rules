"""Check the shipped AI regional policy against local HTTP proxies, without TUN."""
import argparse
import copy
import http.server
import json
from pathlib import Path
import socket
import subprocess
import tempfile
import threading
import time
import urllib.parse
import urllib.request

import yaml
from curated_pools import AI, AI_REGIONS, CLASH_CHECK_INTERVAL

ROOT = Path(__file__).resolve().parents[1]
TARGET = 'Jimmy · AI组'
REGIONS = ['Jimmy · ' + name for name in AI_REGIONS]
PROBE = 'http://probe.example.invalid/ai'
GENERIC = 'http://probe.example.invalid/generic'
PROVIDER = '/providers/proxies/' + urllib.parse.quote('机场', safe='')


def free_port():
    with socket.socket() as sock:
        sock.bind(('127.0.0.1', 0))
        return sock.getsockname()[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--mihomo', type=Path, required=True)
    args = parser.parse_args()
    (ROOT / '.local').mkdir(exist_ok=True)
    runtime = Path(tempfile.mkdtemp(prefix='selection-', dir=ROOT / '.local'))
    cfg = yaml.safe_load((ROOT / 'config/clash-verge-auto.yaml').read_bytes())
    declarations = {g['name']: g for g in cfg['proxy-groups']}
    ordered = [copy.deepcopy(declarations[k]) for k in [TARGET, *REGIONS]]
    assert ordered[0]['proxies'] == REGIONS and ordered[0]['type'] == 'fallback'
    for group in ordered:
        assert group['url'] == 'https://chatgpt.com/' and group['expected-status'] == 200
        assert group['interval'] == CLASH_CHECK_INTERVAL and group['lazy'] is False
        group['url'] = PROBE
        # Compress only the scheduling interval so we can exercise several
        # cascaded regional outages without waiting many real minutes.
        group['interval'] = 2
    for group in ordered[1:]:
        assert group['type'] == 'fallback' and 'tolerance' not in group
        assert group['use'] == ['机场'] and group['empty-fallback'] == 'REJECT'
    health = copy.deepcopy(cfg['proxy-providers']['机场']['health-check'])
    assert health['expected-status'] == 204
    health.update(url=GENERIC, interval=2)
    state = {n: (200, .005) for n in AI}
    usa, singapore, japan = AI_REGIONS.values()
    for n in usa:
        state[n] = (503, .01)
    state[usa[0]] = (204, .005)   # Wrong for ChatGPT, healthy on generic.
    state[usa[1]] = (200, .42)
    state[usa[2]] = (200, .53)
    servers = []
    checks = []
    proc = None

    def record(ok, name):
        if not ok:
            raise AssertionError(name)
        checks.append(name)
        print('PASS', name, flush=True)

    def handler(name):
        class Proxy(http.server.BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def handle(self):
                # Reloading or terminating the fixture cancels in-flight checks.
                try:
                    super().handle()
                except ConnectionError:
                    pass

            def do_CONNECT(self):
                self.send_response(200, 'Connection Established')
                self.end_headers()
                self.handle_one_request()
                self.close_connection = True

            def do_GET(self):
                payload = b''
                if self.path.endswith('/ai'):
                    status, delay = state.get(name, (200, .001))
                    time.sleep(delay)
                elif self.path.endswith('/identity'):
                    status, payload = 200, name.encode('utf-8')
                else:
                    status = 204
                self.send_response(status)
                self.send_header('Content-Length', str(len(payload)))
                self.end_headers()
                if payload:
                    self.wfile.write(payload)
            do_HEAD = do_GET
        return Proxy

    nodes = []
    for name in (*AI, 'HKG A', '美国 I', '美国 B 双倍', '日本 A'):
        server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), handler(name))
        servers.append(server)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        nodes.append(dict(name=name, type='http', server='127.0.0.1', port=server.server_port))
    port, mixed = free_port(), free_port()
    while mixed == port:
        mixed = free_port()
    config = {
        'external-controller': f'127.0.0.1:{port}', 'mixed-port': mixed, 'allow-lan': False,
        'bind-address': '127.0.0.1', 'ipv6': False, 'mode': 'rule', 'dns': {'enable': False},
        'tun': {'enable': False}, 'log-level': 'warning', 'profile': {'store-selected': True},
        'proxy-providers': {'机场': {'type': 'inline', 'payload': nodes, 'health-check': health}},
        'proxy-groups': ordered, 'rules': ['DOMAIN,app.example.invalid,'+TARGET, 'MATCH,REJECT']}
    path = runtime / 'config.yaml'
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))

    def api(route, method='GET', body=None):
        req = urllib.request.Request(f'http://127.0.0.1:{port}' + route, method=method,
                                     data=json.dumps(body).encode() if body else None,
                                     headers={'Content-Type':'application/json'})
        with opener.open(req, timeout=8) as res:
            data = res.read()
            return json.loads(data) if data else None

    def save():
        path.write_text(yaml.safe_dump(config, allow_unicode=True), encoding='utf-8')

    def reload(exits):
        config['proxy-providers']['机场']['payload'] = [n for n in nodes if n['name'] in exits]
        save()
        api('/configs', 'PUT', {'path': str(path)})

    def selected():
        groups = api('/proxies')['proxies']
        region = groups[TARGET]['now']
        assert region in REGIONS
        return groups[region]['now']

    def fresh_request():
        # HTTP forward proxy on the isolated loopback listener. This never
        # uses production connections, a remote airport, or system proxy flags.
        import http.client
        proxy = http.client.HTTPConnection('127.0.0.1', mixed, timeout=4)
        try:
            proxy.request('GET', 'http://app.example.invalid/identity')
            r = proxy.getresponse()
            return r.read().decode() if r.status == 200 else None
        except (OSError, http.client.HTTPException):
            return None
        finally:
            proxy.close()

    def wait_for(condition, limit=30):
        end = time.monotonic() + limit
        while not condition():
            if proc.poll() is not None or time.monotonic() >= end:
                groups = api('/proxies')['proxies']
                print({k: (groups[k]['now'], groups[k]['alive']) for k in (TARGET, *REGIONS)})
                raise AssertionError('selection did not converge after ' + str(checks[-1:]))
            time.sleep(.25)

    def expected(allowed, description):
        wait_for(lambda: selected() in allowed and fresh_request() in allowed)
        record(True, description)

    def providers():
        return {p['name']: p.get('extra', {}) for p in api(PROVIDER)['proxies']}

    def started():
        try:
            return bool(api('/version'))
        except OSError:
            return False

    save()
    try:
        with (runtime / 'core.log').open('w', encoding='utf-8') as log:
            proc = subprocess.Popen([str(args.mihomo.resolve()), '-d', str(runtime), '-f', str(path)],
                                    stdout=log, stderr=subprocess.STDOUT,
                                    creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
            wait_for(started)
            wait_for(lambda: all(PROBE in h and GENERIC in h for key, h in providers().items() if key in AI))
            history = providers()
            record(not history[usa[0]][PROBE]['alive'] and history[usa[0]][GENERIC]['alive'],
                   'Generic 204 does not mask an invalid AI response')
            record(all(PROBE not in h for key, h in history.items() if key not in AI),
                   'Airport lookalikes outside the eight names do not enter the AI probe')
            expected([usa[1]], 'A healthy US exit wins despite much lower delays abroad')
            state[usa[2]] = (200, .23)
            time.sleep(12)
            history = providers()
            advantage = history[usa[1]][PROBE]['history'][-1]['delay'] - history[usa[2]][PROBE]['history'][-1]['delay']
            record(0 < advantage < 350 and fresh_request() == usa[1], 'Small in-region improvement retains the exit')
            state[usa[2]] = (200, .005)
            wait_for(lambda: 0 < providers()[usa[2]][PROBE]['history'][-1]['delay'] < 50)
            expected([usa[1]], 'A faster US alternate does not move a healthy connection')
            state[usa[1]] = (503, .005)
            expected([usa[2]], 'Unhealthy preferred US exit switches within the US')
            state[usa[1]] = (200, .02)
            expected([usa[1]], 'Recovered higher priority exit serves new requests')
            state[usa[2]] = (503, .005)
            expected([usa[1]], 'One US exit fails and the pool returns to another US exit')
            state[usa[1]] = (503, .005)
            expected(singapore, 'All US exits fail and Singapore takes priority over Japan')
            for n in singapore:
                state[n] = (503, .005)
            expected(japan, 'Both preferred regions fail and Japan serves new requests')
            state[japan[0]] = (503, .005)
            wait_for(lambda: all(not h[PROBE]['alive'] for k, h in providers().items() if k in AI))
            # Wrapper 'alive' is not per-URL. Check the individual probe
            # histories above and verify the actual routed connection below.
            wait_for(lambda: selected() in usa)
            # An unhealthy but non-empty fallback can retry its first child.
            # Only provider absence warrants an assertion of native REJECT.
            record(selected() in AI and fresh_request() in AI,
                   'Total AI probe failure stays on the allowlist rather than leaking to a generic exit')
            state[usa[1]] = (200, .02)
            expected([usa[1]], 'US service recovery automatically restores regional preference')
            state[japan[0]] = (200, .005)
            reload([*japan, 'HKG A', '美国 I'])
            expected(japan, 'Empty preferred regions cannot mask a remaining Japanese member')
            reload(['HKG A', '美国 I'])
            wait_for(lambda: selected() == 'REJECT')
            record(fresh_request() is None, 'Empty regional sets fail closed with no generic or direct fallback')
            reload([usa[1], 'HKG A'])
            expected([usa[1]], 'A reloaded non-empty US pool serves fresh requests')
            result = dict(passed=len(checks), checks=checks, retained_advantage_ms=advantage,
                          interval_seconds=2, shipped_interval_seconds=CLASH_CHECK_INTERVAL,
                          boundary='Synthetic loopback HTTP, accelerated timer; no phone, region or account verification.')
            (runtime/'result.json').write_text(json.dumps(result, indent=2), encoding='utf-8')
            print(runtime/'result.json')
    finally:
        if proc is not None and proc.poll() is None:
            proc.terminate()
            proc.wait(timeout=10)
        for server in servers:
            server.shutdown()
            server.server_close()


if __name__ == '__main__':
    main()
