"""Create and verify the dedicated Grafana Viewer over loopback."""
import base64
import json
import time
from pathlib import Path
from urllib import request, error

def api(path, data=None, user='admin', method=None):
    password = Path('.local', user).read_text().strip()
    auth = base64.b64encode(f'{user}:{password}'.encode()).decode()
    req = request.Request('http://127.0.0.1:3000/api/' + path,
        data=json.dumps(data).encode() if data else None, method=method,
        headers={'Authorization':'Basic ' + auth,'Content-Type':'application/json'})
    with request.urlopen(req, timeout=6) as response:
        return json.load(response)

for attempt in range(60):
    try:
        api('health')
        break
    except (error.URLError, ConnectionError):
        time.sleep(2)
else:
    raise SystemExit("Grafana unavailable")
try:
    uid = api('users/lookup?loginOrEmail=viewer')['id']
except error.HTTPError as exc:
    if exc.code != 404:
        raise
    uid = api('admin/users', {'name':'Evaluation', 'login':'viewer',
        'email':'viewer@example.invalid', 'password':Path('.local/viewer').read_text().strip()})['id']
api(f'org/users/{uid}', {'role':'Viewer'}, method='PATCH')
assert api('user/orgs', user='viewer')[0]['role'] == 'Viewer'
assert not api('user', user='viewer')['isGrafanaAdmin']
print('Verified Viewer login. Password stored in .local/viewer on master.')
