#!/usr/bin/env python3
"""boxbench report service. Receives YABS JSON, serves a report page for 24 h."""
import json, os, re, secrets, time, html
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

DATA = "/srv/boxbench-report/data"
TTL = 86400
MAX_BODY = 256 * 1024
ALPHA = "abcdefghjkmnpqrstuvwxyz23456789"
os.makedirs(DATA, exist_ok=True)

def new_id():
    return "".join(secrets.choice(ALPHA) for _ in range(8))

def purge():
    now = time.time()
    for f in os.listdir(DATA):
        p = os.path.join(DATA, f)
        try:
            if now - os.path.getmtime(p) > TTL:
                os.remove(p)
        except OSError:
            pass

def e(x):
    return html.escape(str(x), quote=True)

def mbps(v, unit=None):
    if unit is None and isinstance(v, str):
        parts = v.split()
        v, unit = (parts[0], parts[1]) if len(parts) > 1 else (v, "")
    try:
        v = float(v)
    except Exception:
        return "-"
    u = (unit or "").lower()
    if u.startswith("gbit"): v *= 1000
    elif u.startswith("kbit"): v /= 1000
    return f"{v:,.0f} Mbps"

def speed(kbps):
    try:
        k = float(kbps)
    except Exception:
        return "-"
    return f"{k/1e6:.2f} GB/s" if k >= 1e6 else f"{k/1e3:.0f} MB/s"

def iops(v):
    try:
        v = float(v)
    except Exception:
        return "-"
    return f"{v/1000:.1f}k" if v >= 1000 else f"{v:.0f}"

CSS = """:root{--bg:#fbfaf7;--ink:#1c1b19;--mute:#6f6b63;--rule:#d9d4c8;--soft:#f1ede4;--acc:#b4452c;--mono:"IBM Plex Mono","DejaVu Sans Mono",ui-monospace,monospace;--sans:"IBM Plex Sans","Helvetica Neue",Arial,sans-serif}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.5 var(--sans)}
.wrap{max-width:1040px;margin:0 auto;padding:0 28px}
header{border-bottom:2px solid var(--ink)}header .wrap{display:flex;justify-content:space-between;align-items:baseline;padding-top:22px;padding-bottom:12px;flex-wrap:wrap;gap:6px}
.brand{font:600 19px var(--mono);text-decoration:none;color:var(--ink)}.brand em{font-style:normal;color:var(--acc)}
.id{font:12.5px var(--mono);color:var(--mute)}.id a{color:var(--ink);margin-left:14px}
h1{font:600 28px var(--sans);letter-spacing:-.02em;margin:26px 0 2px}.spec{color:var(--mute);margin-bottom:6px;font-size:14px}
.exp{font:12.5px var(--mono);color:var(--acc);margin-bottom:10px}
h2{font:600 12.5px var(--mono);letter-spacing:.08em;text-transform:uppercase;margin:30px 0 8px;border-bottom:1px solid var(--ink);padding-bottom:6px;display:flex;justify-content:space-between}
h2 span{font-weight:400;color:var(--mute);text-transform:none;letter-spacing:0}
.cols{display:grid;grid-template-columns:1fr 1fr;column-gap:56px}
table{width:100%;border-collapse:collapse;font:13px var(--mono)}
th{font-weight:400;color:var(--mute);text-align:right;padding:6px 0;border-bottom:1px solid var(--rule)}
td{text-align:right;padding:6px 0;border-bottom:1px dotted var(--rule)}th:first-child,td:first-child{text-align:left}td.k{color:var(--mute)}
.gb{display:flex;gap:46px;margin:12px 0}.gb .n{font:600 38px var(--mono);letter-spacing:-.03em;display:block;line-height:1.1}.gb small{color:var(--mute);font:12px var(--mono)}
footer{border-top:2px solid var(--ink);margin-top:44px;padding:16px 0 36px;font:12.5px var(--mono);color:var(--mute)}footer .wrap{display:flex;justify-content:space-between;flex-wrap:wrap;gap:8px}
@media(max-width:820px){.cols{grid-template-columns:1fr}.cols>div+div{margin-top:10px}}"""

def page(rid, d, created):
    cpu = d.get("cpu") or {}
    mem = d.get("mem") or {}
    osd = d.get("os") or {}
    net = d.get("net") or {}
    ipi = d.get("ip_info") or {}
    ram = float(mem.get("ram") or 0) / 1048576
    swap = float(mem.get("swap") or 0) / 1048576
    disk = float(mem.get("disk") or 0) / 1048576
    host = ipi.get("org") or osd.get("distro") or "server"
    spec = f"{cpu.get('model','?')} · {cpu.get('cores','?')} cores · {ram:.1f} GiB RAM · {osd.get('distro','?')} · {osd.get('vm','?')}"
    left = [("CPU", f"{cpu.get('cores','?')} × {cpu.get('freq','?')}"),
            ("AES-NI / VM-x", f"{'yes' if cpu.get('aes') else 'no'} / {'yes' if cpu.get('virt') else 'no'}"),
            ("RAM / Swap", f"{ram:.1f} / {swap:.1f} GiB"),
            ("Disk", f"{disk:.1f} GiB"),
            ("Kernel", osd.get("kernel", "-")),
            ("IPv4 / IPv6", f"{'yes' if net.get('ipv4') else 'no'} / {'yes' if net.get('ipv6') else 'no'}")]
    if ipi:
        left.append(("Network", f"{ipi.get('asn','')} {ipi.get('isp','')}".strip()))
    sysrows = "".join(f"<tr><td class=k>{e(k)}</td><td>{e(v)}</td></tr>" for k, v in left)

    gbhtml = ""
    for key in ("geekbench",):
        for g in d.get(key) or []:
            gbhtml += f"<div><span class=n>{e(g.get('single','-'))}</span><small>geekbench {e(g.get('version',''))} single</small></div><div><span class=n>{e(g.get('multi','-'))}</span><small>multi</small></div>"
            break

    drows = ""
    fio = d.get("fio") or []
    for row in fio:
        drows += f"<tr><td>{e(row.get('bs',''))}</td><td>{speed(row.get('speed_r'))}</td><td>{speed(row.get('speed_w'))}</td><td>{iops(row.get('iops_r'))}</td></tr>"
    disk_html = f"<h2>Disk <span>fio</span></h2><table><tr><th>block</th><th>read</th><th>write</th><th>iops (r)</th></tr>{drows}</table>" if drows else ""

    irows = "".join(
        f"<tr><td>{e(i.get('mode',''))}</td><td>{e(i.get('provider',''))}</td><td>{e(i.get('loc',''))}</td><td>{mbps(i.get('send'))}</td><td>{mbps(i.get('recv'))}</td></tr>"
        for i in d.get("iperf") or [])
    iperf_html = f"<h2>iperf3 <span>public servers</span></h2><table><tr><th>mode</th><th>provider</th><th>location</th><th>send</th><th>recv</th></tr>{irows}</table>" if irows else ""

    srows = "".join(
        f"<tr><td>{e(i.get('region',''))}</td><td>{e(i.get('server',''))}</td><td>{e(i.get('down',''))}</td><td>{e(i.get('up',''))}</td><td>{e(str(i.get('latency','')))} ms</td></tr>"
        for i in d.get("speedtest") or [])
    st_html = f"<h2>speedtest.net <span>random servers</span></h2><table><tr><th>region</th><th>server</th><th>download</th><th>upload</th><th>ping</th></tr>{srows}</table>" if srows else ""

    expires = time.strftime("%d %b %Y, %H:%M WIB", time.gmtime(created + TTL + 7 * 3600))
    made = time.strftime("%d %b %Y, %H:%M WIB", time.gmtime(created + 7 * 3600))
    return f"""<!doctype html><html lang=en><head><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1">
<meta name=robots content="noindex"><title>boxbench · report {e(rid)}</title><link rel=icon href="https://boxbench.co/favicon.svg">
<link href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;600&family=IBM+Plex+Sans:wght@400;600&display=swap" rel=stylesheet>
<style>{CSS}</style></head><body>
<header><div class=wrap><a class=brand href="https://boxbench.co">box<em>bench</em></a><div class=id>report {e(rid)} · {made}<a href="/{e(rid)}.json">json</a></div></div></header>
<main class=wrap><h1>{e(host)}</h1><div class=spec>{e(spec)}</div><div class=exp>available until {expires}</div>
<div class=cols><div><h2>System</h2><table>{sysrows}</table><div class=gb>{gbhtml}</div></div><div>{disk_html}</div></div>
{st_html}{iperf_html}</main>
<footer><div class=wrap><span>boxbench 1.0</span><span>based on yet-another-bench-script</span></div></footer></body></html>"""

class H(BaseHTTPRequestHandler):
    server_version = "boxbench"
    def log_message(self, *a): pass
    def out(self, code, body, ctype="text/html; charset=utf-8", extra=None):
        b = body.encode() if isinstance(body, str) else body
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(b)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Cache-Control", "no-store")
        for k, v in (extra or {}).items(): self.send_header(k, v)
        self.end_headers()
        self.wfile.write(b)
    def do_GET(self):
        purge()
        p = self.path.split("?")[0].strip("/")
        if p == "":
            return self.out(302, "", extra={"Location": "https://boxbench.co"})
        m = re.fullmatch(r"([a-z0-9]{8})(\.json)?", p)
        if not m:
            return self.out(404, "not found", "text/plain")
        f = os.path.join(DATA, m.group(1) + ".json")
        if not os.path.exists(f):
            return self.out(404, "<!doctype html><meta charset=utf-8><title>boxbench</title><body style='font:15px monospace;padding:40px;background:#fbfaf7'>report not found or expired (reports are kept for 24 hours)</body>")
        if m.group(2):
            return self.out(200, open(f).read(), "application/json")
        return self.out(200, page(m.group(1), json.load(open(f)), os.path.getmtime(f)))
    def do_POST(self):
        purge()
        if self.path.split("?")[0] != "/api/submit":
            return self.out(404, "not found", "text/plain")
        try:
            n = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            n = 0
        if n <= 0 or n > MAX_BODY:
            return self.out(413, "bad size", "text/plain")
        try:
            d = json.loads(self.rfile.read(n))
            assert isinstance(d, dict)
        except Exception:
            return self.out(400, "bad json", "text/plain")
        rid = new_id()
        tmp = os.path.join(DATA, rid + ".tmp")
        with open(tmp, "w") as fh: json.dump(d, fh)
        os.rename(tmp, os.path.join(DATA, rid + ".json"))
        return self.out(200, json.dumps({"id": rid, "url": f"https://report.boxbench.co/{rid}"}), "application/json")

if __name__ == "__main__":
    ThreadingHTTPServer(("127.0.0.1", 8097), H).serve_forever()
