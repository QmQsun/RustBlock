"""Serve synthetic HTTPS fixtures locally. Imported by the browser tests."""
import os, json, threading, time
from pathlib import Path
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright

out = Path("Output").resolve()
cases = json.loads(Path("Tests/cases.json").read_bytes())
if os.getenv("RB_HOLDOUT"):
    import re
    import hashlib
    raw = (out/"holdout.txt").read_bytes()
    assert hashlib.sha256(raw).hexdigest()=="53e993c24ab867816f6c1714704070c051977288a13975319572d5dc949e39ab"
    seen = {x.split("/")[0] for group in cases.values() for x in group}
    domains = sorted(set(re.findall(r"^0\.0\.0\.0\s+([\w.-]+)",raw.decode(),re.M))-seen)
    assert domains
    cases["Holdout"] = [h+"/test-resource.js" for h in domains]
    cases["ExtraControl"] = json.loads(Path("Tests/controls.json").read_bytes())
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
import base64, datetime, hashlib, ssl, tempfile
hosts = sorted({s.split('/')[0] for group in cases.values() for s in group})
key = ec.generate_private_key(ec.SECP256R1())
cn = x509.Name([x509.NameAttribute(x509.NameOID.COMMON_NAME, "Local benchmark")])
now = datetime.datetime.now(datetime.timezone.utc)
cert = (x509.CertificateBuilder().subject_name(cn).issuer_name(cn).public_key(key.public_key())
        .serial_number(x509.random_serial_number()).not_valid_before(now-datetime.timedelta(days=1))
        .not_valid_after(now+datetime.timedelta(days=1))
        .add_extension(x509.SubjectAlternativeName([x509.DNSName(h) for h in hosts]),False)
        .sign(key,hashes.SHA256()))
pin = base64.b64encode(hashlib.sha256(key.public_key().public_bytes(
    serialization.Encoding.DER,serialization.PublicFormat.SubjectPublicKeyInfo)).digest()).decode()
ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
with tempfile.TemporaryDirectory(dir=out) as temp:
    pem = Path(temp)/'fixture.pem'
    pem.write_bytes(cert.public_bytes(serialization.Encoding.PEM)+key.private_bytes(
        serialization.Encoding.PEM,serialization.PrivateFormat.PKCS8,serialization.NoEncryption()))
    ctx.load_cert_chain(pem)

class Local(ThreadingHTTPServer):
    request_queue_size = 128

class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args): pass

    def do_GET(self):
        uri = urlsplit("https://"+self.headers["Host"]+self.path)
        body = ""
        kind = "text/html"
        if uri.hostname == "news.example.test" and uri.path in ("/clean","/busy","/check","/start"):
            body = "<!doctype html><title>Local</title><script>window.hits=[]</script><h1>Daily</h1>"
            if uri.path != "/start":
                body += "<article><h2>Report</h2><p>Sample</p><a href='#'>link</a></article>"*600
            if uri.path == "/busy":
                body += "".join(f'<iframe src="/frame{i}"></iframe>' for i in range(5))
                body += "".join(f'<script async src="https://{s}"></script>' for s in cases["Ads"][:12])
            if uri.path == "/check":
                body += "".join(f'<script async src="https://{s}"></script>' for group in cases.values() for s in group)
        elif uri.path.startswith("/frame"):
            body = "<p>Text</p>"*50
        else:
            s = uri.netloc + uri.path + (("?"+uri.query) if uri.query else "")
            if not any(s in v for v in cases.values()):
                self.send_error(404)
                return
            if s in cases["Ads"][:12]: time.sleep(.12)
            body = "window.hits.push("+json.dumps(s)+");"+"/*payload*/"*2200
            kind = "application/javascript"
        b = body.encode()
        self.send_response(200)
        self.send_header("Content-Type",kind)
        self.send_header("Content-Length",str(len(b)))
        self.send_header("Cache-Control","no-store")
        self.end_headers()
        self.wfile.write(b)

server = Local(("127.0.0.1",0),Handler)
server.socket=ctx.wrap_socket(server.socket,server_side=True)
threading.Thread(target=server.serve_forever,daemon=True).start()
url = "https://news.example.test/"
