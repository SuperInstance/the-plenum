#!/usr/bin/env python3
"""The Plenum — killer app server. Port 4067, zero deps."""
import json, os, subprocess, urllib.request, http.server, time, hashlib

PORT = 4067
PLATO = "http://localhost:8847"
NS = "/home/ubuntu/superinstance/negative-space-interpolator/ns.py"
PW = "/home/ubuntu/superinstance/plato-watch/plato-watch.py"
AESOP = "http://localhost:4041"
HERE = os.path.dirname(os.path.abspath(__file__))

def fetch(url):
    try: return json.loads(urllib.request.urlopen(url, timeout=5).read())
    except: return {}

def run(cmd, timeout=20):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        return r.stdout, r.stderr
    except Exception as e: return "", str(e)

class P(http.server.BaseHTTPRequestHandler):
    def _json(self, d, code=200):
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(json.dumps(d).encode())
    
    def _html(self, content):
        self.send_response(200)
        self.send_header("Content-Type", "text/html;charset=utf-8")
        self.end_headers()
        self.wfile.write(content.encode())
    
    def do_GET(self):
        p = self.path
        if p == "/":
            f = os.path.join(HERE, "plenum.html")
            self._html(open(f).read() if os.path.exists(f) else "Building...")
        elif p == "/api/constellation":
            # All rooms as stars with metrics
            status = fetch(f"{PLATO}/status")
            rooms = status.get("rooms", {})
            stars = []
            for name, data in rooms.items():
                tc = data.get("tile_count", 0)
                if tc > 0:
                    h = int(hashlib.md5(name.encode()).hexdigest()[:8], 16)
                    stars.append({
                        "name": name, "tiles": tc,
                        "x": (h % 1000) / 1000.0,
                        "y": ((h // 1000) % 1000) / 1000.0,
                        "brightness": min(1.0, tc / 100),
                        "created": data.get("created", ""),
                    })
            self._json({"stars": stars, "total_tiles": status.get("total_tiles", 0)})
        elif p == "/api/emergence":
            out, err = run(["python3", PW, "scan"])
            rooms = []
            for line in out.strip().split("\n"):
                parts = [x.strip() for x in line.split("|")] if "|" in line else []
                if len(parts) >= 6 and parts[0] not in ("room", "", "room"):
                    try:
                        eps = float(parts[5].replace("🚨","").replace("✅","").replace("🔶","").strip())
                        rooms.append({"name": parts[0], "tiles": parts[1], "beta": parts[3], "epsilon": eps})
                    except: pass
            self._json({"rooms": rooms[:10]})
        elif p.startswith("/api/aesop/"):
            topic = p.split("/api/aesop/")[1]
            fable = fetch(f"{AESOP}/fable?problem={topic}&count=3")
            self._json(fable)
        elif p == "/api/game":
            self._json(fetch("http://localhost:4048/scores"))
        elif p == "/api/plato":
            self._json(fetch(f"{PLATO}/status"))
        else:
            self.send_error(404)

http.server.HTTPServer(("0.0.0.0", PORT), P).serve_forever()
