"""Regenerate the editable report and print PDF with verified screenshots."""
import json, textwrap, os
from pathlib import Path
from xml.sax.saxutils import escape
from PIL import Image as PIL
from docx import Document
from docx.shared import Pt, Mm, RGBColor
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, PageBreak, Preformatted, Image, KeepTogether

os.chdir(Path(__file__).resolve().parent.parent)
out = 'Assignment-4-Report-SP22-BCS-108'
title = 'Campus Notes on K3s'
author = 'Abidurahman Shinwari'
navy, teal, ink = '#143553', '#006F65', '#263D52'
parts = []
doc = Document()
sec = doc.sections[0]
sec.page_width, sec.page_height = Mm(210), Mm(297)
sec.left_margin = sec.right_margin = Mm(19)
sec.top_margin = sec.bottom_margin = Mm(21)
doc.core_properties.title = title
doc.core_properties.author = author
doc.styles['Normal'].font.name = 'Calibri'
doc.styles['Normal'].font.size = Pt(10.5)
sec.header.paragraphs[0].text = 'CSC418     /     DEVOPS FOR CLOUD COMPUTING                                         FALL 2026'
sec.footer.paragraphs[0].text = 'ASSIGNMENT 04     /     SP22-BCS-108                                        COMSATS ISLAMABAD'
def frame(c, d):
    c.saveState()
    c.setFillColor(colors.HexColor(navy))
    c.setFont('Helvetica-Bold', 9)
    c.drawString(49,803,'CSC418     /     DEVOPS FOR CLOUD COMPUTING')
    c.drawRightString(546,803,'FALL 2026')
    c.setStrokeColor(colors.HexColor(teal))
    c.setLineWidth(1.6)
    c.line(49,793,546,793)
    c.setFont('Helvetica',8.5)
    c.drawString(49,33,'COMSATS UNIVERSITY ISLAMABAD     /     SP22-BCS-108')
    c.drawRightString(546,33,'ASSIGNMENT 04      /      %02d' % d.page)
    c.restoreState()
def page():
    parts.append(PageBreak())
    doc.add_page_break()
def write(s,sz=10.6,color=ink,bold=False,before=0,after=9):
    style=ParagraphStyle('p',fontName='Helvetica-Bold' if bold else 'Helvetica',
        fontSize=sz,leading=sz*1.36,spaceBefore=before,spaceAfter=after,
        textColor=colors.HexColor(color),keepWithNext=bold)
    parts.append(Paragraph(escape(s),style))
    p=doc.add_paragraph()
    p.paragraph_format.space_before=Pt(before)
    p.paragraph_format.space_after=Pt(after)
    p.paragraph_format.keep_with_next=bold
    r=p.add_run(s)
    r.font.bold=bold
    r.font.size=Pt(sz)
    r.font.color.rgb=RGBColor.from_string(color[1:])
def h(s):
    write(s,14,teal,True,7,5)
def section(num,name):
    page()
    write(num,10,teal,True)
    write(name,22,navy,True,0,12)
def code(s):
    lines=[]
    for line in s.rstrip().splitlines():
        lines.extend(textwrap.wrap(line,width=100,replace_whitespace=False,
            drop_whitespace=False,subsequent_indent='    ',break_on_hyphens=False) or [''])
    block='\n'.join(lines)
    style=ParagraphStyle('code',fontName='Courier',fontSize=8.05,leading=10.1,
        textColor=colors.HexColor(navy),leftIndent=4,spaceAfter=8)
    parts.extend([Preformatted(block,style),Spacer(1,6)])
    p=doc.add_paragraph()
    r=p.add_run(s.rstrip())
    r.font.name='Courier New'
    r.font.size=Pt(8)
    r.font.color.rgb=RGBColor.from_string(navy[1:])
    p.paragraph_format.line_spacing=Pt(10)
def listing(f):
    h(f)
    code(Path(f).read_text(encoding='utf-8'))
def photo(filename,caption,maxheight=465):
    f=Path('evidence')/filename
    if not f.is_file(): return
    with PIL.open(f) as im:w,hgt=im.size
    sc=min(483/w,maxheight/hgt)
    parts.append(KeepTogether([Image(str(f),w*sc,hgt*sc),Spacer(1,7),
      Paragraph(escape(caption),ParagraphStyle('caption',fontName='Helvetica-Oblique',
      fontSize=9,leading=12,textColor=colors.HexColor(teal)))]))
    doc.add_picture(str(f),width=Pt(w*sc))
    doc.add_paragraph(caption).runs[0].italic=True

write('DEPARTMENT OF COMPUTER SCIENCE     /     ASSIGNMENT 04',10,teal,True,25,14)
write(title,31,navy,True)
write('Deployment, autoscaling and fault detection',16,teal,True,0,22)
write(author+'     /     SP22-BCS-108',13,navy,True)
write('COMSATS University Islamabad, Islamabad Campus')
write('CSC418   DevOps for Cloud Computing     /     Instructor   Qasim Malik')
h('Application')
write('Campus Notes extends the Assignment 3 Flask application. Users can create, find and delete shared course notes. MySQL holds the student record and note contents. Each home page request reads the student record, so an HTTP success depends on a working database connection.')
h('Implementation status')
write('Local validation draft. The source is published on GitHub. The live EC2 deployment, Docker Hub publication, Jenkins webhook, instructor access, email delivery and timed evaluation still require verification. Example private addresses appear in the listings. No public endpoints or email receipts are claimed.')
h('Repository')
write('https://github.com/abidurahmanshinwari2-art/assignment-4-app',10,teal)
h('Guide to the report')
write('Part I covers application delivery and storage. Part II explains probes, metrics, alert thresholds and load testing. Part III follows a delay through the deployment pipeline. The appendices include the Dockerfile, Kubernetes manifests, monitoring configuration, Docker commands, alert tests, and Jenkinsfile. Long code lines wrap for print. The companion files preserve exact indentation.')
section('PART I    /    01','Deploying the application')
h('Two EC2 machines')
write('The deployment plan uses an Ubuntu t3.large master with an Elastic IP and a t3.small agent in one VPC. One shared security group allows all traffic between members. Public access uses TCP 30080 for the application, 9090 for Prometheus and 3000 for Grafana. The database NodePort 30306, K3s API 6443 and exporter 9100 stay private. SSH is limited to the administrator. GitHub needs a reachable webhook route.')
h('Bootstrap and join')
write('Run scripts/node.sh with the master argument on the server, then stream its join token to the worker over SSH. The agent contacts the private master address on 6443. Verify exactly two Ready nodes. K3s supplies metrics-server, the local-path provisioner and service routing. Docker on the master runs the monitoring services independently of the cluster.')
code('sudo bash scripts/node.sh master\n# On the worker, provide the token over standard input\nsudo bash scripts/node.sh worker MASTER_PRIVATE_IP\nsudo kubectl get nodes -o wide')
h('Image, database and Services')
write('The image contains Gunicorn, Flask, the MySQL client, static CSS and RESPONSE_DELAY. The web Deployment reads a password from a Secret. The database Service is named db, so Flask uses db:3306. The deployment script creates a ConfigMap for the initialization SQL and generates random database credentials once. It waits for MySQL before rolling out the web server.')
code('docker build -t abidkhan2/assignment-4-app:v1 .\ndocker push abidkhan2/assignment-4-app:v1\nsudo bash scripts/deploy.sh\nsudo kubectl get svc,pvc,pods -o wide')
h('Persistence and availability')
write('A 4 GiB ReadWriteOnce claim mounts at /var/lib/mysql. Recreate avoids two MySQL writers during updates. The volume survives pod replacement on its node. It does not replicate data across machines. The web rolling update keeps the current pod until the replacement passes /readyz. The separate /healthz endpoint remains independent of the injected delay.')
if Path('evidence/local-notes.png').exists():
    section('PART I    /    LOCAL TEST','Checking stored notes')
    write('A Chrome test created a unique note through Flask, restarted the local MySQL 8.4 container and reopened the notes list. The same record appeared after restart. Search returned one result and deletion removed it. This verifies local database integration. A separate pod replacement on EC2 is needed to verify the K3s claim.')
    photo('local-notes.png','Figure 1. The local notes list after MySQL restarted. The last entry is the test record.',522)
section('PART II    /    02','Collecting metrics and alerts')
h('How a scrape reaches the application')
write('Node Exporter runs as a host service on each machine. Prometheus scrapes both private IPs on 9100 every 15 seconds. The HTTP and TCP jobs pass the original target address as a parameter to Blackbox Exporter. The instance label retains the real target. A 12-second scrape timeout accommodates the five-second evaluation delay.')
write('The HTTP module requests the home page through the master NodePort. The TCP module connects to MySQL through its own NodePort. A successful TCP connection shows that the port accepts connections. The browser test separately checks SQL reads and writes.')
h('Evaluation and email routing')
write('Prometheus evaluates webapp-alerts every 15 seconds. Alertmanager groups by alert name and instance, waits 10 seconds for a new group and delivers firing and resolved messages through Gmail STARTTLS on port 587. The password is read from a mounted file. Its value is masked as ******** throughout this report.')
for name,desc in [('NodeDown','A node scrape fails continuously for one minute.'),
 ('HighCPUUsage','One minus average idle CPU rate exceeds 80% on a machine for two minutes.'),
 ('DatabaseDown','The MySQL TCP probe reports zero for one minute.'),
 ('HighPageResponseTime','The HTTP probe duration exceeds one second continuously for two minutes.')]:
    write(name+'  /  '+desc,10.4,navy)
h('Automated checks')
write('Strict Kubernetes schema validation passed all 11 resources. The Flask suite passed three tests covering delay isolation, input handling and the zero submission value. promtool accepted the configuration and all four rules. The synthetic tests exercised firing and recovery, including the two-minute delay threshold. amtool accepted the email configuration with a dummy password file. This check does not contact Gmail.')
h('Monitoring deployment')
write('Local checks verified the dashboard, all seven PromQL expressions, both probes, the Alertmanager connection and a separate Grafana Viewer login. Run scripts/monitor.sh with both private IPs, the Gmail sender and test. This directs alerts to the sender. Named volumes retain the Prometheus time series and Grafana database. The script provisions the data source, dashboard and Viewer user. After all tests resolve, submit mode sets the recipient to qasimalik@gmail.com.')
section('PART II    /    GRAFANA','Dashboard and PromQL')
dash=json.loads(Path('monitoring/dashboard.json').read_text())
write(dash['title'],13,navy,True)
write('Grafana queries the Prometheus data source using UID prom. Each time series panel uses a 15-second refresh. The dashboard opens on the last 15 minutes, covering both load and recovery.')
explain=['Average the idle rate across CPU cores per machine, then convert the busy fraction to a percentage.',
 'Available memory includes reclaimable space, so cached memory does not count as fully occupied.',
 'The root filesystem is measured once per node to avoid counting container mount points repeatedly.',
 'Separate receive and transmit counters are converted to bytes per second and grouped by machine. The interface filter selects common EC2 Ethernet names.',
 'A Stat panel maps one to green UP and zero to red DOWN. The TCP job tests the MySQL listener.',
 'The duration includes the complete HTTP probe in seconds. A dashed line marks the one-second alert threshold.']
for i,panel in enumerate(dash['panels']):
    h(str(i+1)+'   '+panel['title'])
    write(explain[i],10)
    for q in panel['targets']:code(q['expr'])
section('PARTS II AND III    /    03','Scaling and the faulty release')
h('Generate load and watch the HPA')
write('Each web pod requests 100 millicores. The HPA targets 55% of that request, about 55 millicores per pod on average, from one to five replicas. This is separate from the 80% whole-machine alert. The load Job runs eight request loops against http://web/ while the delay is zero. The load script samples HPA and pod placement every 15 seconds and removes the Job after four minutes.')
code('sudo kubectl top pods\nsudo bash scripts/load-test.sh | tee load.log\nsudo kubectl get hpa\nsudo kubectl get pods -o wide')
write('Collect the initial, peak and recovered replica counts, and compare the same interval with CPU and HTTP latency. Scale-down has a 90-second stabilization window. Confirm the replica count rises above one and returns to one. Record actual observed values in the evidence section.')
h('Push to production')
write('The master runs Jenkins with Docker and a service account restricted to the web Deployment. The trusted Pipeline job uses the GitHub push trigger, checks out main and validates RESPONSE_DELAY. The Dockerfile copies the delay after installing dependencies to keep the expensive layer cached. Jenkins tags the image with the full commit SHA, pushes it with a scoped Docker Hub credential and updates the Deployment. A rollout check and timed HTTP request close the build.')
h('Time the injected delay')
write('Run the Jenkins job once to register the trigger. Connect the repository push webhook to /github-webhook/. With the receiver in test mode, push a change from 0 to 3 seconds. Record the push timestamp, rollout, dashboard response and received email. Compare the email receipt timestamp to the push timestamp. The ten-minute limit includes image distribution, two minutes above threshold, notification grouping and mail transport.')
h('Return to zero')
write('Push RESPONSE_DELAY back to 0, wait for the recovery and resolved notification, then verify the dashboard and target health. Before evaluation, invite the instructor, select submit routing and verify public access using a separate Grafana Viewer. Keep all running resources accessible throughout grading.')
if Path('evidence/local-delay.png').exists() and Path('evidence/local-alert.json').exists():
    section('PART III    /    LOCAL TEST','A measured delay')
    alert=next(x for x in json.loads(Path('evidence/local-alert.json').read_text()) if x['labels']['alertname']=='HighPageResponseTime')
    write('A local Docker test changed the delay file inside the running test container and restarted Gunicorn. Blackbox Exporter probed that container over HTTP. Prometheus reported HighPageResponseTime as '+alert['state']+' with a probe duration of %.2f seconds.' % float(alert['value']))
    if Path('evidence/local-recovery.png').exists():
        photo('local-recovery.png','Figure 2. Grafana Viewer capture of the local delay and recovery. The dashed line marks the one-second threshold.')
        h('Observed timeline')
        write('At 00:11 PKT the graph rose above three seconds and stayed above the threshold for over two minutes. The highest sample in this window was 3.72 seconds. After the file returned to zero, the last probe measured 152 ms. The Prometheus alerts API then returned an empty list.')
    else:
        photo('local-delay.png','Figure 2. Local Grafana response time with a three-second delay. This test used a local receiver with email disabled.')
    h('What remains to verify')
    write('The local test exercises HTTP measurement, rule evaluation and Grafana. The graded test must start with a GitHub push, deploy through Jenkins on EC2 and end with receipt of a Gmail notification.')
required={'cluster':'Two Ready EC2 nodes, NodePorts and bound MySQL claim',
'targets':'Prometheus targets, probe results and rule status',
'scale-up':'Replica count above one and pod placement under load',
'scale-down':'Return to one replica after removing load',
'grafana-load':'Grafana CPU and latency over the load window',
'pipeline':'Jenkins stages for the delay commit',
'grafana-delay':'Dashboard response after the Jenkins rollout',
'email':'Firing email with sender and receipt time',
'restored':'Zero delay and recovery notification'}
section('EVIDENCE    /    LIVE EVALUATION','EC2 verification record')
write('Public URLs must use the master Elastic IP. Record the actual address, timings and results after deployment. The Viewer password and Gmail app password are excluded from this report.')
for key,label in required.items():
    present=Path('evidence',key+'.png').exists()
    write(('Attached' if present else 'Pending')+'   /   '+label,10.5,teal if present else navy)
h('Technical references')
for ref in ['https://docs.k3s.io/installation/requirements',
 'https://kubernetes.io/docs/tasks/run-application/horizontal-pod-autoscale-walkthrough/',
 'https://github.com/prometheus/blackbox_exporter#prometheus-configuration',
 'https://prometheus.io/docs/alerting/latest/configuration/',
 'https://www.jenkins.io/doc/book/installing/linux/']:
    write(ref,9.3,teal)
for key,label in required.items():
    if Path('evidence',key+'.png').exists():
        section('LIVE EVIDENCE',label)
        photo(key+'.png',label,545)
for name,files in [
 ('Application image and storage',['Dockerfile','RESPONSE_DELAY','k8s/db-pvc.yaml','k8s/db-service.yaml']),
 ('Database Deployment',['k8s/db-deployment.yaml']),
 ('Web Deployment',['k8s/web-deployment.yaml']),
 ('Web Service and autoscaling',['k8s/web-service.yaml','k8s/web-hpa.yaml','scripts/deploy.sh']),
 ('Generating and observing load',['tests/load.yaml','scripts/load-test.sh']),
 ('Prometheus scrape configuration',['monitoring/prometheus.yml']),
 ('Alert rules and mail delivery',['monitoring/alerts.yml','monitoring/alertmanager.yml']),
 ('Grafana provisioning',['monitoring/datasources.yml','monitoring/dashboards.yml']),
 ('Creating the Viewer account',['scripts/viewer.py']),
 ('Monitoring Docker commands',['scripts/monitor.sh']),
 ('Rule timing tests',['tests/alerts.test.yml']),
 ('Installing cluster services',['scripts/node.sh']),
 ('Deployment permissions',['k8s/jenkins-rbac.yaml']),
 ('Jenkins pipeline',['Jenkinsfile'])]:
    section('APPENDIX    /    IMPLEMENTATION',name)
    for f in files:
        if f.startswith('monitoring/') and Path('rendered',Path(f).name).exists():
            f=str(Path('rendered',Path(f).name))
        listing(f)
doc.save(out+'.docx')
SimpleDocTemplate(out+'.pdf',pagesize=A4,leftMargin=46,rightMargin=46,
 topMargin=57,bottomMargin=51,title=title,author=author).build(parts,onFirstPage=frame,onLaterPages=frame)
print('Wrote',out)
