"""Accept GitHub events from nginx, verify the signature, forward pushes to Jenkins."""
import hashlib
import hmac
import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import URLError

secret = Path(os.environ["CREDENTIALS_DIRECTORY"], "webhook").read_bytes().strip()
if len(secret) < 32:
    raise ValueError('Missing webhook secret')

class Handler(BaseHTTPRequestHandler):
    def do_POST(self):
        if self.path != '/github-webhook/':
            return self.send_error(404)
        try:
            size = int(self.headers.get('Content-Length', '0'))
        except ValueError:
            return self.send_error(400)
        if not 0 < size <= 4 * 1024 * 1024:
            return self.send_error(413)
        body = self.rfile.read(size)
        signature = 'sha256=' + hmac.new(secret,body,hashlib.sha256).hexdigest()
        if not hmac.compare_digest(signature, self.headers.get('X-Hub-Signature-256','')):
            return self.send_error(403)
        event = self.headers.get('X-GitHub-Event')
        try:
            data = json.loads(body)
        except ValueError:
            return self.send_error(400)
        if data.get('repository',{}).get('full_name') != 'abidurahmanshinwari2-art/assignment-4-app':
            return self.send_error(403)
        if event == 'push' and data.get('ref') == 'refs/heads/main' and not data.get('deleted'):
            headers = {'Content-Type':'application/json','X-GitHub-Event':'push',
                       'X-GitHub-Delivery':self.headers.get('X-GitHub-Delivery','')}
            try:
                with urlopen(Request('http://127.0.0.1:8080/github-webhook/',data=body,
                                     headers=headers),timeout=20) as response:
                    response.read()
            except URLError:
                return self.send_error(502)
        self.send_response(204)
        self.end_headers()

ThreadingHTTPServer(('127.0.0.1',8765),Handler).serve_forever()
