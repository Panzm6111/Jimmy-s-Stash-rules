"""Full remote profile reload checks; synthetic loopback services, no real client changes."""
import argparse,copy,http.server,json,os,shutil,socket,subprocess,threading,time,urllib.request,urllib.error,urllib.parse
from pathlib import Path
import yaml
from curated_pools import TIKTOK_CHOICES
import curated_pools
import cat_pools
from airports import CAT_CLASH, NCLOUD_CLASH

ROOT=Path(__file__).resolve().parents[1]

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--mihomo',type=Path,required=True)
    parser.add_argument('--country-mmdb',type=Path,required=True)
    parser.add_argument('--cat', action='store_true', help='Exercise Cat Rules')
    parser.add_argument('--real-interval',action='store_true',
                        help='Keep the shipped Top fallback timer during synthetic airport refreshes')
    args=parser.parse_args()
    if not args.mihomo.is_file() or not args.country_mmdb.is_file():parser.error('Existing core and MMDB required')
    import tempfile
    base=ROOT/'.local/clash-auto-native-check';base.mkdir(parents=True,exist_ok=True)
    runtime=Path(tempfile.mkdtemp(prefix='fixture-',dir=base))
    shutil.copyfile(args.country_mmdb,runtime/'Country.mmdb')
    state={'airport_version':1,'rule_version':1,'airport_requests':0,'airport_ua_matched':0,'airport_available':False}
    checks=[]
    waits=[]
    dns_connects=[]
    dns_routes=[]
    def check(ok,label):
        if not ok:raise AssertionError(label)
        checks.append(label)
    tiers = cat_pools.TIERS if args.cat else curated_pools.AI_REGIONS
    fast = cat_pools.FAST if args.cat else curated_pools.NODE_FAST
    manual = cat_pools.AI_MANUAL if args.cat else {}
    leaves = {**tiers, **{'首选 · ' + key: value for key, value in manual.items()}, '最优速组': fast}
    if args.cat:
        leaves[cat_pools.FIXED] = (cat_pools.FIXED_EXIT,)
        leaves[cat_pools.MANUAL_FIRST] = (cat_pools.MANUAL_EXIT,)
    top=(cat_pools.TOP if args.cat else curated_pools.AI_TOP12)
    choices=list(cat_pools.AI_CHOICES) if args.cat else [top, '自动节点']
    regions=[r for r in tiers]
    usa, *eu_slots, asia = tiers.values()
    europe = sum(eu_slots, ())
    fixtures = set(sum(leaves.values(), ()))
    def rejected_ai(groups):
        ai=groups['AI组']
        return (ai['type']=='Selector' and ai['all']==choices and ai['now']==top
                and groups[top]['type']=='Fallback' and groups[top]['all']==regions
                and all(groups[g]['type']=='URLTest' and groups[g]['now']=='REJECT' for g in regions))
    check_url='http://generic-probe.example.invalid/health'
    ai_url='http://ai-probe.example.invalid/health'
    targets={'generic-probe.example.invalid:80':204, 'ai-probe.example.invalid:80':200}
    def node(name):
        if name in {'HKG A', *sorted(fixtures)}:
            return {'name':name,'type':'http','server':'127.0.0.1','port':fixture.server_port,
                    'headers':{'X-Fixture-Node':urllib.parse.quote(name,safe='')}}
        return {'name':name,'type':'socks5','server':'127.0.0.1','port':9}
    class Fixture(http.server.BaseHTTPRequestHandler):
        def log_message(self,*args):pass
        def handle(self):
            try:super().handle()
            except ConnectionError:pass  # Reload cancels outstanding fixture probes.
        def do_CONNECT(self):
            if self.path in targets:
                self.send_response(200);self.end_headers()
                self.handle_one_request();self.close_connection=True
                return
            # Accept CONNECT so a DNS fixture does not spuriously mark a working
            # proxy down. Stop at the TLS ClientHello without external traffic.
            self.send_response(200);self.end_headers()
            self.connection.settimeout(3)
            header=self.rfile.read(5)
            if len(header)==5 and header[:2]==b'\x16\x03':
                hello=self.rfile.read(int.from_bytes(header[3:],'big'))
                if hello[:1]==b'\x01':
                    dns_connects.append((self.path, urllib.parse.unquote(self.headers.get('X-Fixture-Node',''))))
            self.wfile.write(b'\x15\x03\x03\x00\x02\x02\x28')  # fatal handshake_failure
            self.close_connection=True
        def do_HEAD(self):
            if self.path in (check_url,ai_url,'/health'):
                status=targets.get(self.headers.get('Host','').split(':')[0]+':80',404)
                self.send_response(status);self.send_header('Content-Length','0');self.end_headers()
            else:self.send_error(404)
        def do_GET(self):
            if self.path in (check_url,ai_url,'/health'):
                self.do_HEAD();return
            if self.path=='/airport.yaml':
                state['airport_requests']+=1
                if not state['airport_available']:
                    self.send_error(503);return
                if self.headers.get('User-Agent')!='clash-verge/v2.5.8':
                    body=b'dmxlc3M6Ly9zeW50aGV0aWMtaW52YWxpZA=='
                    self.send_response(200);self.send_header('Content-Length',str(len(body)));self.end_headers();self.wfile.write(body);return
                state['airport_ua_matched']+=1
                names=['美国','日本','台湾','TikTok','US-synthetic' if state['airport_version']==1 else 'US-updated']
                if state['airport_version']==2:
                    names.extend(['HKG A', *sorted(fixtures),
                                  usa[0]+' 备用', '美国 b'])
                    names=list(dict.fromkeys(names))
                elif state['airport_version']==3:
                    names=['HKG A']  # HKG A is reachable only through explicit emergency mode.
                elif state['airport_version']==4:
                    names=[asia[0],europe[0],'HKG A']
                elif state['airport_version']==5:
                    names=[asia[0],'HKG A']
                obj={'proxies':[node(n) for n in names]}
            elif self.path.startswith('/rules/'):
                idx=int(self.path.rsplit('/',1)[1]);behavior=state['rule_behaviors'][idx];prefix='DOMAIN,' if behavior=='classical' else '';obj={'payload':[prefix+'one.example.invalid']+([prefix+'two.example.invalid'] if state['rule_version']==2 else [])}
            else:self.send_error(404);return
            body=yaml.safe_dump(obj,allow_unicode=True).encode()
            self.send_response(200);self.send_header('Content-Length',str(len(body)));self.end_headers();self.wfile.write(body)
    class Loopback(http.server.ThreadingHTTPServer):
        # Windows refuses new connections when simultaneous probe and provider
        # fetches overflow the small default listen backlog.
        request_queue_size=128
    fixture=Loopback(('127.0.0.1',0),Fixture)
    threading.Thread(target=fixture.serve_forever,daemon=True).start()
    with socket.socket() as s:s.bind(('127.0.0.1',0));api_port=s.getsockname()[1]
    opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
    def api(path,method='GET',body=None):
        data=json.dumps(body).encode() if body is not None else None
        req=urllib.request.Request(f'http://127.0.0.1:{api_port}'+path,data=data,method=method,headers={'Content-Type':'application/json'})
        with opener.open(req,timeout=15) as r:
            result=r.read();return json.loads(result) if result else None
    def await_exit(pool,allowed):
        # URLTest may briefly report a stale member. Its parent Fallback
        # caches health separately until the next scheduled group probe.
        start=time.monotonic()
        deadline=start+15+(fixture_interval if pool==top else 0)
        while True:
            group=api('/proxies/'+urllib.parse.quote(pool,safe=''))
            if group['now'] in allowed and group['now'] in group['all']:
                waits.append(dict(pool=pool,exit=group['now'],seconds=round(time.monotonic()-start,2)))
                return
            if time.monotonic()>=deadline:
                raise AssertionError(pool+' did not switch to an eligible exit')
            time.sleep(.2)
    public=yaml.safe_load((ROOT/(CAT_CLASH if args.cat else NCLOUD_CLASH)).read_text(encoding='utf-8'))
    shipped_interval=next(g['interval'] for g in public['proxy-groups'] if g['name']==top)
    fixture_interval=shipped_interval if args.real_interval else 2
    private_url=f'http://127.0.0.1:{fixture.server_port}/airport.yaml'
    def prepared(source):
        config=copy.deepcopy(source)
        config.update({'external-controller':f'127.0.0.1:{api_port}','mixed-port':0,'mode':'rule',
                       'tun':{'enable':False},'log-level':'warning'})
        # Keep the published DNS policy active while private fixtures use literal loopback IPs.
        config['dns'].update(listen='127.0.0.1:0', nameserver=['udp://127.0.0.1:9'])
        config['proxy-providers']['机场'].update(url=private_url,path='./airport.yaml',proxy='DIRECT')
        config['proxy-providers']['机场']['health-check']['url']=check_url
        for group in config['proxy-groups']:
            if 'url' in group:
                group['url']=ai_url if group['expected-status']==200 else check_url
            if group['name']==top:
                group['interval']=fixture_interval
        config['proxy-providers']['机场']['payload']=[node(n) for n in ['跳转域名{请勿连接}:example.invalid','美国','日本','台湾','TikTok','US-synthetic']]
        for i,p in enumerate(config['rule-providers'].values()):
            state.setdefault('rule_behaviors',{})[i]=p['behavior']
            p.update(url=f'http://127.0.0.1:{fixture.server_port}/rules/{i}',path=f'./rules/{i}.yaml',proxy='DIRECT')
        return config
    path=runtime/'config.yaml'
    def save(value):path.write_text(yaml.safe_dump(value,allow_unicode=True,sort_keys=False),encoding='utf-8')
    config=prepared(public)
    # Start as an existing device with the old same-name selector. Force a
    # non-default saved choice of 总代理, then load the current profile in place.
    old=copy.deepcopy(config)
    # Simulate the previous selector with a saved choice that is now obsolete.
    old_top='AI Top10'
    previous=next(g for g in old['proxy-groups'] if g['name']=='AI组')
    previous.update(proxies=[old_top,'自动节点'])
    old_leaf=next(g.copy() for g in old['proxy-groups'] if g['name']==regions[0])
    old_leaf.update(name=old_top,filter='^(美国 B|美国 C|美国 E|美国 G|美国 H|台湾 B|台湾 D|新加坡 C|德国|西班牙)$')
    old['proxy-groups']=[g for g in old['proxy-groups'] if g['name'] not in [top,*regions,*manual]]
    old['proxy-groups'].append(old_leaf)
    idx=next(i for i,g in enumerate(old['proxy-groups']) if g['name']=='TikTok')
    old['proxy-groups'][idx]={'name':'TikTok','type':'select','proxies':['香港','总代理']}
    old['proxy-groups'].append({'name':'海外AI','type':'select','proxies':['香港','总代理']})
    old['proxy-groups'].append({'name':'GeminiClaude','type':'select','proxies':['香港']})
    save(old)
    env={k:v for k,v in os.environ.items() if k.lower() not in {'http_proxy','https_proxy','all_proxy','no_proxy'}}
    process=None
    try:
        with (runtime/'core.log').open('w',encoding='utf-8') as log:
            process=subprocess.Popen([str(args.mihomo),'-d',str(runtime),'-f',str(path)],stdout=log,stderr=subprocess.STDOUT,env=env,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
            deadline=time.monotonic()+25
            while True:
                try:
                    groups=api('/proxies')['proxies'];providers=api('/providers/rules')['providers']
                    if all(v['ruleCount']==1 for v in providers.values()) and 'US-synthetic' in groups['手动节点']['all']:break
                except (OSError,ValueError):pass
                if process.poll() is not None or time.monotonic()>deadline:raise RuntimeError('Fixture initialization failed; inspect local log')
                time.sleep(.2)
            tiktok_path='/proxies/'+urllib.parse.quote('TikTok',safe='')
            api(tiktok_path,'PUT',{'name':'总代理'})
            check(api(tiktok_path)['now']=='总代理','legacy TikTok selector stores an explicit general-pool choice')
            legacy_path='/proxies/'+urllib.parse.quote('海外AI',safe='')
            api(legacy_path,'PUT',{'name':'香港'})
            check(api(legacy_path)['now']=='香港','previous AI selector had an explicit Hong Kong selection')
            ai_path='/proxies/'+urllib.parse.quote('AI组',safe='')
            api(ai_path,'PUT',{'name':'自动节点'})
            api(ai_path,'PUT',{'name':old_top})
            check(api(ai_path)['now']==old_top,'a saved Top10 choice exists before migration')
            save(config);api('/configs','PUT',{'path':str(path)})
            groups=api('/proxies')['proxies']
            migrated=groups['TikTok']
            social_names=list(TIKTOK_CHOICES)
            # Both public profiles default to Japan. The legacy builder keeps its own ordering.
            social_names.insert(0, social_names.pop(social_names.index('日本')))
            check(migrated['type']=='Selector' and migrated['all']==social_names and migrated['now']==social_names[0],
                  'TikTok drops invalid prior choices and uses the airport default')
            api(tiktok_path,'PUT',{'name':'欧洲'})
            check(len(providers)==len(public['rule-providers']),'all remote rule providers load')
            check(state['airport_requests']>0 and not (runtime/'airport.yaml').exists(),
                  'private fallback supplies nodes with failed first download and no cache')
            check('跳转域名{请勿连接}:example.invalid' not in groups['手动节点']['all'],
                  'airport informational redirect entry is excluded from selectable nodes')
            api('/proxies/'+urllib.parse.quote('手动节点',safe=''),'PUT',{'name':'US-synthetic'})
            state['airport_available']=True
            api('/providers/proxies/'+urllib.parse.quote('机场',safe=''),'PUT')
            check((runtime/'airport.yaml').exists(),'successful later download replaces startup fallback with a cache')
            check(state['airport_ua_matched']>0,'airport fetch requests Clash YAML through explicit client user agent')
            check({g['name'] for g in public['proxy-groups']} <= groups.keys() and not any(n.startswith('Jimmy · ') for n in groups),
                  'all published policy groups and the download failover group load')
            check(groups['AI组']['type']=='Selector' and groups['AI组']['now']==top and
                  {old_top,'海外AI','GeminiClaude','AI · 美国',
                   'AI · 新加坡','AI · 日本'}.isdisjoint(groups),
                  'AI migration drops the old Top10 choice and starts on Top')
            check(all(not n.startswith('Jimmy · ') and n not in ('DIRECT','REJECT')
                      for n in groups['手动节点']['all']), 'manual group contains only real exits')
            members=groups['手动节点']['all']
            check(all(n in members for n in ['美国','日本','台湾','TikTok']),'same-name airport nodes coexist with groups')
            check(groups['总代理']['now']=='AI组','both public profiles default to AI for general proxy')
            if args.cat:
                check(groups['手动节点']['now']==cat_pools.MANUAL_FIRST, 'manual first choice is the pinned US line')
            check(not groups['AI组']['hidden'],'unified AI pool is visible')
            check(all(groups[n]['all']==['REJECT'] for n in leaves),
                  'all absent curated names fail closed')
            fixed = {'DIRECT','REJECT'}
            for declaration in public['proxy-groups']:
                name = declaration['name']
                if declaration['type'] != 'select':
                    continue
                if name == '手动节点':
                    check('US-synthetic' in groups[name]['all'], name + ' exposes individual nodes')
                else:
                    check(all(member in {g['name'] for g in public['proxy-groups']} or member in fixed for member in groups[name]['all']),
                          name + ' only exposes groups and built-in policies')
            check(groups['新加坡']['all']==['REJECT'],'empty region rejects instead of direct fallback')
            check(rejected_ai(groups),'empty Top rejects without switching to the available general pool')
            next_public=copy.deepcopy(public)
            next_public['proxy-groups'].append({'name':'remote-update-fixture','type':'select','proxies':['美国']})
            next_public['rule-providers']['remote-update-fixture']=copy.deepcopy(public['rule-providers']['海外AI'])
            next_public['rules'].insert(0,'RULE-SET,remote-update-fixture,remote-update-fixture')
            next_config=prepared(next_public);save(next_config)
            api('/configs','PUT',{'path':str(path)})
            groups=api('/proxies')['proxies']
            check('remote-update-fixture' in groups,'new group arrives after complete profile reload')
            check(api('/rules')['rules'][0]['proxy']=='remote-update-fixture','new rule priority takes effect')
            deadline=time.monotonic()+10
            while api('/providers/rules')['providers'].get('remote-update-fixture',{}).get('ruleCount')!=1 and time.monotonic()<deadline:time.sleep(.1)
            check(api('/providers/rules')['providers'].get('remote-update-fixture',{}).get('ruleCount')==1,'new provider declaration loads rules after reload')
            check(next_config['proxy-providers']['机场']['url']==private_url,'private airport URL survives public structural update')
            check(rejected_ai(groups),'empty AI pool still rejects after reload')
            state['airport_version']=2
            api('/providers/proxies/'+urllib.parse.quote('机场',safe=''),'PUT')
            members=api('/proxies')['proxies']['手动节点']['all']
            check('US-updated' in members and 'US-synthetic' not in members,'airport node refresh propagates without profile replacement')
            api('/providers/proxies/'+urllib.parse.quote('机场',safe='')+'/healthcheck')
            social=api(tiktok_path)
            check(social['all']==social_names and social['now']=='欧洲',
                  'TikTok keeps the explicit European group across reload and airport checks')
            loaded=api('/proxies')['proxies']
            for name, nodes in leaves.items():
                check(set(loaded[name]['all'])==set(nodes), name+' loads only its exact names')
            check(loaded['AI组']['all']==choices and loaded['AI组']['now']==top,
                  'AI selector keeps Top as default after provider refresh')
            if args.cat:
                check(members[0]==cat_pools.MANUAL_FIRST and cat_pools.MANUAL_EXIT not in members,
                      'manual US exit occurs exactly once and precedes provider order')
                members=[cat_pools.MANUAL_EXIT,*members[1:]]
            check(loaded['自动节点']['type']=='URLTest' and
                  set(loaded['自动节点']['all'])==set(members),
                  'emergency pool exposes all eligible airport exits including Hong Kong')
            master=set(loaded['总代理']['all'])
            check('手动节点' in master and master.isdisjoint(set(members)-{g['name'] for g in public['proxy-groups']}),
                  'master links to manual selection without exposing individual nodes')
            check(set(loaded['欧洲']['all'])==set(europe), 'European group matches European fixtures')
            for choice in social_names:
                api(tiktok_path,'PUT',{'name':choice})
                check(api(tiktok_path)['now']==choice, 'TikTok accepts '+choice)
            api(tiktok_path,'PUT',{'name':'欧洲'})
            await_exit(regions[0],usa)
            await_exit(top,{regions[0]})
            def check_dns(host,allowed,scope):
                dns_connects.clear()
                try:
                    result = api('/dns/query?name=' + host + '&type=A')
                except urllib.error.HTTPError as error:
                    result = error.read().decode('utf-8', errors='replace')
                tunnels = list(dns_connects)
                dns_routes.append(dict(host=host,scope=scope,tunnels=tunnels))
                if not tunnels or 'handshake failure' not in str(result) or any(n not in allowed for _,n in tunnels):
                    print(host,tunnels,str(result)[:250],flush=True)
                check(bool(tunnels) and 'handshake failure' in str(result) and
                      all(dest in ('1.1.1.1:443','8.8.8.8:443') and node_name in allowed
                          for dest, node_name in tunnels),
                      host + ': native DNS tunnels use dedicated resolvers via '+scope)
            for host in ('auth.openai.com', 'oauth2.googleapis.com', 'aicode.clients.google.com', 'appmiaoda.com', 'one.example.invalid'):
                # one.example.invalid exists only in the freshly loaded provider payload.
                check_dns(host,usa,'the preferred US pool')
            airport_path='/providers/proxies/'+urllib.parse.quote('机场',safe='')
            for version,index,allowed,host in ((4,1,europe,'eu.openai.com'),(5,len(regions)-1,asia,'asia.openai.com')):
                state['airport_version']=version
                api(airport_path,'PUT')
                api(airport_path+'/healthcheck')
                await_exit(regions[index],allowed)
                await_exit(top,{regions[index]})
                check_dns(host,allowed,regions[index])
            state['airport_version']=3
            api(airport_path,'PUT')
            for region in regions:
                await_exit(region,{'REJECT'})
            check(rejected_ai(api('/proxies')['proxies']),'airport removal leaves Top selection closed')
            api(ai_path,'PUT',{'name':'自动节点'})
            await_exit('自动节点',{'HKG A'})
            check_dns('api.openai.com',{'HKG A'},'the explicitly selected Hong Kong emergency exit')
            state['airport_version']=2
            api(airport_path,'PUT')
            api(ai_path,'PUT',{'name':top})
            api(airport_path+'/healthcheck')
            await_exit(regions[0],usa)
            await_exit(top,{regions[0]})
            check_dns('chatgpt.com',usa,'the restored preferred US pool')
            state['rule_version']=2
            api('/providers/rules/'+urllib.parse.quote('基础广告',safe=''),'PUT')
            check(api('/providers/rules')['providers']['基础广告']['ruleCount']==2,'advertising rules refresh independently')
            invalid=copy.deepcopy(next_config);invalid['rules']=['MATCH,missing-fixture-group'];save(invalid)
            rejected=False
            try:api('/configs','PUT',{'path':str(path)})
            except urllib.error.HTTPError:rejected=True
            check(rejected and 'remote-update-fixture' in api('/proxies')['proxies'],'core rejects invalid reload and keeps running configuration')
            save(config);api('/configs','PUT',{'path':str(path)})
            check('remote-update-fixture' not in api('/proxies')['proxies'],'previous profile can be restored')
    finally:
        if process is not None and process.poll() is None:
            process.terminate()
            try:process.wait(timeout=5)
            except subprocess.TimeoutExpired:process.kill();process.wait(timeout=5)
        fixture.shutdown();fixture.server_close()
    result={'passed':len(checks),'checks':checks,'actual_client_modified':False,
            'shipped_fallback_interval':shipped_interval,'fixture_fallback_interval':fixture_interval,
            'observed_waits':waits,'dns_routes':dns_routes,
            'boundary':'Native fixture checks only; does not test Clash Verge timer or real airport connectivity.'}
    (runtime/'result.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(dict(result,report=str(runtime/'result.json')),ensure_ascii=False))

if __name__=='__main__':main()
