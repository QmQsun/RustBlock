"""Exercise the original release ZIP, then the popup in a separate test copy."""
from fixture import out, url, pin, hosts, server, sync_playwright, json, cases
import sys, zipfile, tempfile

def check(pw, channel, folder, popup_test):
    extension = folder/'Package'
    with zipfile.ZipFile(out/'RustBlock.zip') as archive:
        archive.extractall(extension)
    if popup_test:
        # A background tab has no toolbar gesture. Only this test copy gets tabs access.
        m = json.loads((extension/'manifest.json').read_bytes())
        m['permissions'].append('tabs')
        m['background'] = {'service_worker':'test.js'}
        (extension/'manifest.json').write_text(json.dumps(m))
        (extension/'test.js').write_text('chrome.runtime.onInstalled.addListener(()=>{});')
    c = pw.chromium.launch_persistent_context(folder/'Profile',channel=channel,
        headless=True,ignore_default_args=['--disable-extensions'],args=[
        '--enable-unsafe-extension-debugging','--disable-sync','--disable-background-networking',
        '--proxy-server=http://127.0.0.1:1','--proxy-bypass-list='+';'.join(hosts),
        '--ignore-certificate-errors-spki-list='+pin,
        '--host-resolver-rules='+','.join(f'MAP {h} 127.0.0.1:{server.server_port}' for h in hosts)])
    try:
        c.browser.new_browser_cdp_session().send('Extensions.loadUnpacked',{'path':str(extension)})
        p = c.pages[0]
        p.goto(url+'check')
        initial = sorted(p.evaluate("hits"))
        assert 'pagead2.googlesyndication.com/pagead/js/adsbygoogle.js' not in initial
        assert 'news.example.test/app.js' in initial
        print(channel,c.browser.version,'passed through',len(initial))
        if not popup_test:
            return initial
        w = c.service_workers[0] if c.service_workers else c.wait_for_event('serviceworker')
        with c.expect_page() as opened:
            w.evaluate("()=>chrome.tabs.create({active:false,url:chrome.runtime.getURL('popup.html')})")
        popup = opened.value
        popup.set_default_timeout(5000)
        def click(selector):
            popup.locator(selector).evaluate('b=>b.click()')
            popup.locator('#extra:enabled').wait_for(state="attached")
            assert not popup.locator('#note').inner_text().startswith(('Could','设置失败'))
            p.reload()
            return sorted(p.evaluate('hits'))
        popup.locator('#toggle:enabled').wait_for(state="attached")
        assert click('#extra') != initial
        assert w.evaluate("()=>chrome.declarativeNetRequest.getEnabledRulesets()")==['network']
        assert click('#extra') == initial
        total = sum(map(len,cases.values()))
        assert len(click('#toggle')) == total
        assert click('#toggle') == initial
        assert len(click('#toggle')) == total
        assert click('#sites button') == initial
        print(channel,'extra list, pause, resume and remove passed')
        return initial
    finally:
        c.close()

with sync_playwright() as pw:
    for channel in sys.argv[1:] or ['msedge','chrome']:
        results=[]
        for test in (False,True):
            with tempfile.TemporaryDirectory(dir=out,ignore_cleanup_errors=True) as root:
                results.append(check(pw,channel,out/root,test))
        assert results[0]==results[1]
