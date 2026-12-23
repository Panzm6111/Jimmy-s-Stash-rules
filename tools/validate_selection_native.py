"""Exercise the regional AI fallback and manual emergency pool with loopback proxies."""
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
from curated_pools import CLASH_CHECK_INTERVAL
import curated_pools
import cat_pools
from airports import CAT_CLASH, NCLOUD_CLASH

ROOT = Path(__file__).resolve().parents[1]
TARGET = 'AI组'
AUTOMATIC = '自动节点'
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
    parser.add_argument('--cat', action='store_true', help='Exercise Cat Rules')
    args = parser.parse_args()
    AI_REGIONS = cat_pools.TIERS if args.cat else curated_pools.AI_REGIONS
    AI = sum(AI_REGIONS.values(), ())
    TOP = (cat_pools.TOP if args.cat else curated_pools.AI_TOP12)
    REGIONS = [name for name in AI_REGIONS]
    manual = cat_pools.AI_MANUAL if args.cat else {}
    primary = ['首选 · ' + key for key in manual]
    pinned = sum(manual.values(), ())
    CHOICES = list(cat_pools.AI_CHOICES) if args.cat else [TOP, AUTOMATIC]
    (ROOT / '.local').mkdir(exist_ok=True)
    runtime = Path(tempfile.mkdtemp(prefix='selection-', dir=ROOT / '.local'))
    cfg = yaml.safe_load((ROOT / (CAT_CLASH if args.cat else NCLOUD_CLASH)).read_bytes())
    declarations = {g['name']: g for g in cfg['proxy-groups']}
    ordered = [copy.deepcopy(declarations[k]) for k in [TARGET, *CHOICES, *REGIONS, *primary]]
    selector, top, automatic, *pools = ordered
    assert selector['proxies'] == CHOICES and selector['type'] == 'select'
    assert top['type'] == 'fallback' and top['proxies'] == REGIONS
    assert len(set(AI)) == len(AI) == (7 if args.cat else 12)
    for group in [top, *pools]:
        assert group['url'] == 'https://chatgpt.com/' and group['expected-status'] == 200
        assert group['interval'] == (1200 if group['name'] in (*manual, *primary, cat_pools.FIXED) else CLASH_CHECK_INTERVAL) and group['lazy'] is False and group['hidden']
        group.update(url=PROBE, interval=2)
    for group in pools:
        if group['name'] in manual:
            assert group['proxies'] == ['首选 · ' + group['name'], TOP] and group['type'] == 'fallback'
            continue
        assert group['use'] == ['机场'] and group['tolerance'] == (50 if group['name'] in (*primary, cat_pools.FIXED) else 200)
        assert group['type'] == 'url-test' and group['empty-fallback'] == 'REJECT'
    health = copy.deepcopy(cfg['proxy-providers']['机场']['health-check'])
    assert health['expected-status'] == automatic['expected-status'] == 204
    assert health['url'] == automatic['url']
    assert automatic['type'] == 'url-test' and automatic['empty-fallback'] == 'REJECT'
    automatic.update(url=GENERIC, interval=2)
    health.update(url=GENERIC, interval=2)
    state = {n: (503, .01) for n in AI}
    us, *eu_slots, asia = AI_REGIONS.values()
    europe = sum(eu_slots, ())
    contender = us[0] if args.cat else us[2]
    state[us[0]] = (204, .005)  # Wrong for ChatGPT, healthy on generic.
    state[us[1]] = (200, .32)
    if args.cat:
        for line in europe[1:]:
            state[line] = (200, .01)
    else:
        state[contender] = (200, .68)
    state[europe[0]] = (200, .14)
    state[asia[0]] = (200, .005)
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
    for name in (*AI, *pinned, *(x + ' 备用' for x in pinned), 'HKG A', '香港 1', '美国 b', '美国 B 双倍', '美国 G', '新加坡 C'):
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
        if pool in manual:
            pool = groups[pool]['now']
        if pool == TOP:
            pool = groups[TOP]['now']
            assert pool in REGIONS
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
                print({k: (groups[k]['now'], groups[k]['alive']) for k in (TARGET, *CHOICES, *REGIONS, *primary)})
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
                   and groups[TARGET]['now'] == TOP, 'The AI selector starts on the curated pool')
            record(groups[TOP]['all'] == REGIONS and all(set(groups[k]['all']) == set(members)
                   for k,members in zip(REGIONS,AI_REGIONS.values())), 'Ordered pools contain only exact eligible exits')
            record(set(groups[AUTOMATIC]['all']) == {n['name'] for n in nodes},
                   'Emergency mode includes the entire eligible airport, including Hong Kong')
            wait_for(lambda: all(GENERIC in h and (key not in AI + pinned or PROBE in h)
                                 for key, h in providers().items()))
            history = providers()
            record(not history[us[0]][PROBE]['alive'] and history[us[0]][GENERIC]['alive'],
                   'Generic 204 does not mask an invalid AI response')
            record(all(PROBE not in h for key, h in history.items() if key not in AI + pinned),
                   'Airport lookalikes outside the curated names do not enter the AI probe')
            expected([us[1]], 'US beats faster European and Asian alternatives')
            state[contender] = (200, .19)
            time.sleep(5)
            expected([us[1]], 'A 130 ms improvement does not displace the healthy US exit')
            state[us[1]] = (503, .005)
            expected([contender], 'A failed probe triggers automatic reselection within the US')
            state[contender] = (200, .68)
            state[us[-1]] = (200, .005)
            expected([us[-1]], 'A substantially faster healthy US exit takes new traffic')
            state[contender] = state[us[-1]] = (503, .005)
            expected([europe[0]], 'No healthy US exit: Europe wins despite lower latency in Asia')
            if args.cat:
                for previous, following in zip(europe, europe[1:]):
                    state[previous] = (503, .005)
                    expected([following], 'Ordered European fallback: ' + following)
                state[europe[-1]] = (503, .005)
            else:
                state[europe[0]] = (503, .005)
            expected([asia[0]], 'No healthy US or European exit: Asia takes new traffic')
            state[us[1]] = (200, .32)
            expected([us[1]], 'US recovery restores the preferred region despite faster Asia')
            state[us[1]] = state[asia[0]] = (503, .005)
            wait_for(lambda: all(not h[PROBE]['alive'] for k, h in providers().items() if k in AI))
            # A non-empty URLTest group may retry a failed member. Only
            # absence of eligible names implies native REJECT.
            all_failed_exit = fresh_request()
            record(api('/proxies')['proxies'][TARGET]['now'] == TOP
                   and selected() in AI and (all_failed_exit is None or all_failed_exit in AI),
                   'All AI probes failing does not implicitly enable the emergency pool')
            print('All probes down, synthetic identity response:', all_failed_exit, flush=True)
            state[europe[0]] = (200, .14)
            state[asia[0]] = (200, .005)
            expected([europe[0]], 'European service recovery is recognized automatically')
            reload([europe[0],asia[0],'HKG A'])
            expected([europe[0]], 'An empty US pool does not mask the available European fallback')
            reload([asia[0],'HKG A'])
            expected([asia[0]], 'Empty US and European pools do not mask the Asian fallback')
            reload(['HKG A'])
            wait_for(lambda: selected() == 'REJECT')
            record(fresh_request() is None, 'An empty curated pool rejects until manual intervention')
            for group, (exit_name,) in manual.items():
                choose(group)
                record(selected() == 'REJECT' and fresh_request() is None, group + ' fails closed when absent')
                reload([exit_name + ' 备用', exit_name, 'HKG A'])
                expected([exit_name], group + ' selects exactly its named exit')
                reload(['HKG A'])
            if args.cat:
                choose(cat_pools.FIXED)
                reload([us[1], 'HKG A'])
                record(selected() == 'REJECT' and fresh_request() is None,
                       'Fixed Korea rejects even with a healthy Top7 alternative')
                reload([cat_pools.FIXED_EXIT, us[1], 'HKG A'])
                expected([cat_pools.FIXED_EXIT], 'Fixed Korea recovers on the exact exit')
                reload(['HKG A'])
            choose(AUTOMATIC)
            expected(['HKG A'], 'Explicit emergency selection can reach Hong Kong')
            reload(['香港 1'])
            expected(['香港 1'], 'A saved emergency choice follows an airport replacement')
            choose(TOP)
            record(selected() == 'REJECT' and fresh_request() is None,
                   'Manual return to an empty curated pool stops emergency traffic')
            state[us[1]] = (200, .02)
            reload([us[1], 'HKG A'])
            expected([us[1]], 'Returning eligible members restore default curated routing')
            # Replay a saved legacy selection only in this throw-away controller.
            from selection_compat import selection_plan
            before = {'Jimmy · AI组': {'type': 'Selector', 'now': 'Jimmy · 自动节点'},
                      'Jimmy · 自动节点': {'type': 'URLTest'},
                      'Jimmy · 已下架': {'type': 'Selector', 'now': 'DIRECT'}}
            plan, unresolved = selection_plan(before, api('/proxies')['proxies'])
            record(plan == {TARGET: AUTOMATIC} and unresolved == {'已下架'}, 'Old selector names map unambiguously')
            choose(plan[TARGET])
            record(selected() in (us[1], 'HKG A'), 'Migrated selection references the current provider')
            result = dict(passed=len(checks), checks=checks, all_failed_exit=all_failed_exit,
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
