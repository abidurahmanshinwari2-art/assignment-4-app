"""Run as root on the new master. Optionally supply the Docker Hub token via stdin."""
import base64, json, sys, os
from pathlib import Path
from urllib import request,parse,error
from http.cookiejar import CookieJar
from xml.sax.saxutils import escape

base='http://127.0.0.1:8080/'
password=Path('/var/lib/jenkins/secrets/initialAdminPassword').read_text().strip()
opener=request.build_opener(request.HTTPCookieProcessor(CookieJar()))
headers={'Authorization':'Basic '+base64.b64encode(('admin:'+password).encode()).decode()}
def api(path,data=None):
    h=headers.copy()
    if data is not None:
        h['Content-Type']='application/xml' if data else 'application/x-www-form-urlencoded'
        data=data.encode()
    with opener.open(request.Request(base+path,headers=h,data=data),timeout=30) as response:
        return response.read()
crumb=json.loads(api('crumbIssuer/api/json'))
headers[crumb['crumbRequestField']]=crumb['crumb']
if '--token' in sys.argv:
    token=sys.stdin.read().strip()
    if not token or any(c.isspace() for c in token):
        raise SystemExit('Missing or invalid token')
    xml=f"""<com.cloudbees.plugins.credentials.impl.UsernamePasswordCredentialsImpl>
    <scope>GLOBAL</scope><id>dockerhub-a4</id><description>Assignment 4 publish</description>
    <username>abidkhan2</username><password>{escape(token)}</password>
    </com.cloudbees.plugins.credentials.impl.UsernamePasswordCredentialsImpl>"""
    endpoint='credentials/store/system/domain/_/'
    try:
        api(endpoint+'credential/dockerhub-a4/api/json')
    except error.HTTPError as e:
        if e.code!=404:raise
        api(endpoint+'createCredentials',xml)
    else:
        api(endpoint+'credential/dockerhub-a4/config.xml',xml)
    print('Docker Hub credential registered')
pipeline=Path('Jenkinsfile').read_text()
if '--build-only' in sys.argv:
    pipeline = pipeline.split("        stage('Publish') {")[0] + '    }\n}\n'
script=escape(pipeline)
xml=f"""<flow-definition plugin="workflow-job">
<description>CSC418 Assignment 4. Deploy the main branch after a signed GitHub push.</description>
<keepDependencies>false</keepDependencies>
<properties>
  <com.coravy.hudson.plugins.github.GithubProjectProperty plugin="github">
    <projectUrl>https://github.com/abidurahmanshinwari2-art/assignment-4-app/</projectUrl>
  </com.coravy.hudson.plugins.github.GithubProjectProperty>
  <org.jenkinsci.plugins.workflow.job.properties.PipelineTriggersJobProperty>
    <triggers><com.cloudbees.jenkins.GitHubPushTrigger plugin="github"><spec></spec></com.cloudbees.jenkins.GitHubPushTrigger></triggers>
  </org.jenkinsci.plugins.workflow.job.properties.PipelineTriggersJobProperty>
</properties>
<definition class="org.jenkinsci.plugins.workflow.cps.CpsFlowDefinition" plugin="workflow-cps">
  <script>{script}</script><sandbox>true</sandbox>
</definition>
<disabled>false</disabled>
</flow-definition>"""
job='assignment-4-app'
if job in [j['name'] for j in json.loads(api('api/json?tree=jobs[name]'))['jobs']]:
    api('job/'+job+'/config.xml',xml)
else:
    api('createItem?name='+job,xml)
print('Jenkins job',json.loads(api('job/'+job+'/api/json?tree=name,buildable')))

if '--start' in sys.argv:
    api('job/'+job+'/build','')
    print('Build requested')
