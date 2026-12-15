"""Exercise the AI selector and both automatic pools with loopback HTTP proxies."""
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
from curated_pools import AI, AI_CHOICES, AI_TOP8, CLASH_CHECK_INTERVAL

ROOT = Path(__file__).resolve().parents[1]
TARGET = 'Jimmy · AI组'
TOP8 = 'Jimmy · ' + AI_TOP8
AUTOMATIC = 'Jimmy · 自动节点'
CHOICES = ['Jimmy · ' + name for name in AI_CHOICES]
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
    ordered = [copy.deepcopy(declarations[k]) for k in [TARGET, *CHOICES]]
    selector, top8, automatic = ordered
    assert selector['proxies'] == CHOICES == [TOP8, AUTOMATIC] and selector['type'] == 'select'
    assert top8['url'] == 'https://chatgpt.com/' and top8['expected-status'] == 200
    assert top8['interval'] == CLASH_CHECK_INTERVAL and top8['lazy'] is False
    assert top8['use'] == ['机场'] and len(set(AI)) == len(AI) == 8
    health = copy.deepcopy(cfg['proxy-providers']['机场']['health-check'])
    assert health['expected-status'] == automatic['expected-status'] == 204
    assert health['url'] == automatic['url']
    for group, url in ((top8, PROBE), (automatic, GENERIC)):
        assert group['type'] == 'url-test' and group['empty-fallback'] == 'REJECT'
        # Keep the shipped filters, tests and selector. Local HTTP endpoints
        # and an accelerated schedule let us replay failures in isolation.
        group.update(url=url, interval=2)
    health.update(url=GENERIC, interval=2)
    state = {n: (503, .01) for n in AI}
    state[AI[0]] = (204, .005)   # Wrong for ChatGPT, healthy on generic.
    state[AI[1]] = (200, .12)
    state[AI[2]] = (200, .55)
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
    for name in (*AI, 'HKG A', '香港 1', '美国 b', '美国 B 双倍', '日本 A'):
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
        pool = groups[TARGET]['now']
        assert pool in CHOICES
        return groups[pool]['now']

    def choose(pool):
        route = '/proxies/' + urllib.parse.quote(TARGET, safe='')
        api(route, 'PUT', {'name': pool})
        record(api(route)['now'] == pool, 'Manual AI selection takes effect: ' + pool)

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
                print({k: (groups[k]['now'], groups[k]['alive']) for k in (TARGET, *CHOICES)})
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
            groups = api('/proxies')['proxies']
            record(groups[TARGET]['type'] == 'Selector' and groups[TARGET]['all'] == CHOICES
                   and groups[TARGET]['now'] == TOP8, 'The AI selector starts on the top eight')
            record(set(groups[TOP8]['all']) == set(AI), 'Only exact non-Hong-Kong names enter the top eight')
            record(set(groups[AUTOMATIC]['all']) == {n['name'] for n in nodes},
                   'Emergency mode includes the entire eligible airport, including Hong Kong')
            wait_for(lambda: all(GENERIC in h and (key not in AI or PROBE in h)
                                 for key, h in providers().items()))
            history = providers()
            record(not history[AI[0]][PROBE]['alive'] and history[AI[0]][GENERIC]['alive'],
                   'Generic 204 does not mask an invalid AI response')
            record(all(PROBE not in h for key, h in history.items() if key not in AI),
                   'Airport lookalikes outside the eight names do not enter the AI probe')
            expected([AI[1]], 'A lower-latency healthy AI exit serves a new request')
            state[AI[1]] = (503, .005)
            expected([AI[2]], 'A failed probe triggers automatic reselection within the eight')
            state[AI[-1]] = (200, .005)
            expected([AI[-1]], 'A substantially faster healthy member takes new traffic')
            state[AI[2]] = state[AI[-1]] = (503, .005)
            wait_for(lambda: all(not h[PROBE]['alive'] for k, h in providers().items() if k in AI))
            # A non-empty URLTest group may retry a failed member. Only
            # absence of eligible names implies native REJECT.
            record(api('/proxies')['proxies'][TARGET]['now'] == TOP8
                   and selected() in AI and fresh_request() in AI,
                   'All AI probes failing does not implicitly enable the emergency pool')
            state[AI[1]] = (200, .02)
            expected([AI[1]], 'An eligible member automatically recovers for new AI requests')
            reload(['HKG A'])
            wait_for(lambda: selected() == 'REJECT')
            record(fresh_request() is None, 'An empty top eight rejects until manual intervention')
            choose(AUTOMATIC)
            expected(['HKG A'], 'Explicit emergency selection can reach Hong Kong')
            reload(['香港 1'])
            expected(['香港 1'], 'A saved emergency choice follows an airport replacement')
            choose(TOP8)
            record(selected() == 'REJECT' and fresh_request() is None,
                   'Manual return to an empty top eight stops emergency traffic')
            reload([AI[1], 'HKG A'])
            expected([AI[1]], 'Returning eligible members restore default top-eight routing')
            result = dict(passed=len(checks), checks=checks,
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
