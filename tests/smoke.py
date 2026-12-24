"""Round-trip a unique test note. Pass --restart-local only in the Docker test lab."""
import argparse
import subprocess
import time
from uuid import uuid4
from playwright.sync_api import sync_playwright
import requests

p = argparse.ArgumentParser()
p.add_argument('url')
p.add_argument('--restart-local', action='store_true')
p.add_argument('--screenshot')
args = p.parse_args()
url = args.url.rstrip('/')
def wait_ready():
    for _ in range(60):
        try:
            if requests.get(url + '/readyz', timeout=5).ok:
                return
        except requests.RequestException:
            pass
        time.sleep(2)
    raise RuntimeError("Database readiness failed")

wait_ready()
with sync_playwright() as pw:
    browser = pw.chromium.launch(channel='chrome', headless=True)
    page = browser.new_page(viewport={'width':1100,'height':850})
    assert page.goto(url).status == 200
    page.click('#open-notes')
    title = 'Persistence check ' + uuid4().hex[:8]
    page.fill('#note-title', title)
    page.fill('#note-body', 'Saved through Flask and read back from MySQL.')
    page.click('#save-note')
    page.wait_for_selector('#flash')
    if args.restart_local:
        assert url == 'http://127.0.0.1:15080'
        subprocess.run(['docker','restart','a4-mysql'], check=True)
        wait_ready()
        print("Restarted local MySQL")
    page.goto(url + '/notes')
    row = page.locator('.note').filter(has_text=title)
    assert row.count() == 1
    if args.screenshot:
        page.screenshot(path=args.screenshot, full_page=True)
    page.fill('#search', title)
    page.click('#search-button')
    page.wait_for_selector('#note-count:text("Notes shown: 1")')
    row.locator('button').click()
    page.wait_for_selector('#flash:text("Note deleted.")')
    assert row.count() == 0
    print('PASS create, read, search and delete,', title)
    browser.close()
