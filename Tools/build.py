"""Run from the project root. Python 3.11+, rustc 2021 edition."""
import json, hashlib, os, re, subprocess, shutil, sys, zipfile
from pathlib import Path

support = os.environ.get('RUSTBLOCK_PAYPAL_URL', 'https://paypal.me/znsun').strip()
if support and not re.fullmatch(
    r'https://(?:paypal\.me/[a-zA-Z0-9]{1,20}|www\.paypal\.com/(?:paypalme/[a-zA-Z0-9]{1,20}|ncp/payment/[A-Z0-9]+|donate/\?hosted_button_id=[A-Z0-9]+))/?',
    support
):
    sys.exit('Expected a public HTTPS PayPal link without an email address or tracking parameters.')

out = Path('Output')
out.mkdir(exist_ok=True)
rust = out/'Rust/bin/rustc.exe'
rust = str(rust) if rust.exists() else 'rustc'
lists = []
paths = []
for name in ('easylist', 'easyprivacy', 'easylistchina','light'):
    url = ('https://easylist-downloads.adblockplus.org/' if name.endswith('china')
           else 'https://easylist.to/easylist/') + name + '.txt'
    if name == 'light':
        url = 'https://raw.githubusercontent.com/hagezi/dns-blocklists/main/adblock/light.txt'
    path = out/(name+'.txt')
    if '--offline' not in sys.argv:
        subprocess.run(['curl','-fsSL','--retry','2',url,'-o',str(path)],check=True)
    data = path.read_bytes()
    assert len(data) > 100000 and data.startswith(b'[Adblock')
    version = re.search(rb'! Version: ([\d.]+)',data)[1].decode()
    lists.append(dict(name=name,version=version,url=url,sha256=hashlib.sha256(data).hexdigest()))
    paths.append(path)
for test in [True,False]:
    exe = out/('unit.exe' if test else 'compile.exe')
    subprocess.run([rust,'--edition=2021','Tools/compiler.rs','-o',exe]+(['--test'] if test else []),check=True)
    if test:
        subprocess.run([exe],check=True)
    else:
        subprocess.run([exe,out/'network.json',*paths[:3],Path('Rules/network.txt')],check=True)
        subprocess.run([exe,out/'light.json',paths[3]],check=True)
rules = json.loads((out/'network.json').read_bytes())
assert 1000 < len(rules) + len(json.loads((out/'light.json').read_bytes())) <= 30000
dst = out/'RustBlock'
dst.mkdir(exist_ok=True)
files = ['manifest.json','popup.html','popup.js','NOTICE.txt','GPL-3.0.txt']
files.extend(json.loads(Path('Extension/manifest.json').read_bytes())['icons'].values())
for name in files:
    shutil.copy(Path('Extension')/name,dst)
if support:
    popup = dst/'popup.js'
    js = popup.read_text(encoding='utf8')
    marker = "const supportUrl = '';"
    if js.count(marker) != 1:
        sys.exit('Missing PayPal link placeholder.')
    popup.write_text(js.replace(marker, f'const supportUrl = {json.dumps(support)};'),encoding='utf8')
shutil.copy('LICENSE',dst)
shutil.copy(out/'network.json',dst)
covered = {h for rule in rules for h in rule['condition'].get('requestDomains', [])}
light = json.loads((out/'light.json').read_bytes())
for rule in light:
    condition = rule['condition']
    condition['requestDomains'] = [h for h in condition['requestDomains']
        if not any('.'.join(h.split('.')[i:]) in covered for i in range(h.count('.')))]
light = [r for r in light if r['condition']['requestDomains']]
assert light
(dst/'light.json').write_text(json.dumps(light,separators=(',',':')),encoding='utf8')
print(sum(len(r['condition']['requestDomains']) for r in light),'additional third-party domains')
(dst/'lists.json').write_text(json.dumps(lists,indent=2)+'\n',encoding='utf8')
with zipfile.ZipFile(out/'RustBlock.zip','w',zipfile.ZIP_DEFLATED) as z:
    for name in sorted(files+['network.json','light.json','lists.json','LICENSE']):
        item = zipfile.ZipInfo(name)
        item.external_attr = 0o100644 << 16
        z.writestr(item,(dst/name).read_bytes(),compress_type=zipfile.ZIP_DEFLATED)
print(len(rules)+len(light),'rules packaged')
