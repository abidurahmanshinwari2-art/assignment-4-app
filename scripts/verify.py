"""Run on the master to check deployment before grading. No credentials are printed."""
import json
import subprocess
from pathlib import Path
from urllib.request import urlopen, Request
from base64 import b64encode
from urllib.parse import urlencode

def get(url, auth=False):
    req = Request('http://127.0.0.1:' + url)
    if auth:
        login = 'viewer:' + Path('.local/viewer').read_text().strip()
        req.add_header('Authorization', 'Basic ' + b64encode(login.encode()).decode())
    with urlopen(req, timeout=12) as response:
        return json.load(response)

def check(value, label):
    if not value:
        raise SystemExit('FAIL ' + label)
    print('PASS ' + label)

def kube(*args):
    return json.loads(subprocess.check_output(['kubectl','get',*args,'-o','json']))

def query(expr):
    return get('9090/api/v1/query?' + urlencode({'query':expr}))['data']['result']

def main():
    nodes = kube('nodes')['items']
    check(len(nodes)==2 and all(any(c['type']=='Ready' and c['status']=='True'
          for c in n['status']['conditions']) for n in nodes), 'two Ready nodes')
    check(sum('node-role.kubernetes.io/control-plane' in n['metadata']['labels']
          for n in nodes)==1, 'one control plane')
    check(kube('pvc','mysql-data')['status']['phase']=='Bound', 'MySQL storage')
    for name, port in [('web',30080),('db',30306)]:
        spec = kube('svc',name)['spec']
        check(spec['type']=='NodePort' and spec['ports'][0]['nodePort']==port, name+' NodePort')
        check(kube('deploy',name)['status'].get('readyReplicas',0)>0,name+' ready')
    check(kube('hpa','web')['status'].get('currentMetrics'), 'HPA receives metrics')
    targets=get('9090/api/v1/targets')['data']['activeTargets']
    check(len(targets)>=4 and all(t['health']=='up' for t in targets),'Prometheus targets')
    probes=query('probe_success')
    check({v['metric']['job'] for v in probes} >= {'blackbox-http','blackbox-tcp'}
          and all(float(v['value'][1])==1 for v in probes),'HTTP and TCP probes')
    groups=get('9090/api/v1/rules')['data']['groups']
    rules={r['name'] for g in groups if g['name']=='webapp-alerts' for r in g['rules']}
    check({'HighCPUUsage','DatabaseDown','NodeDown','HighPageResponseTime'}<=rules,'alert names')
    check(get('9090/api/v1/alertmanagers')['data']['activeAlertmanagers'],'connected Alertmanager')
    check(get('3000/api/user/orgs',True)[0]['role']=='Viewer','Grafana Viewer login')
    dash=get('3000/api/dashboards/uid/csc418-cluster',True)['dashboard']
    check(dash['title']=='SP22-BCS-108 Cluster Monitoring' and len(dash['panels'])>=6,'dashboard')
    for panel in dash['panels']:
        for target in panel['targets']:
            check(len(query(target['expr'])) >= (2 if panel['id']<=4 else 1),
                  panel['title']+' '+target['refId'])
    check(Path('RESPONSE_DELAY').read_text().strip()=='0','local delay reset')
    check(float(query('probe_duration_seconds{job="blackbox-http"}')[0]['value'][1])<=1,
          'home page responds within one second')
    check(not get('9090/api/v1/alerts')['data']['alerts'], 'no active or pending alerts')

if __name__=='__main__':
    main()
