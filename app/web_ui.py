"""Phone dashboard (V3): local PWA, dark UI.

Stdlib HTTP server bound to 127.0.0.1 by default. Dashboard: simulated
Ear/Lip pair, battery, mic state, assistant state, private mode, and
history deletion. This is the Phone Brain UI prototype; a native app is
a later phase. Nothing here is a hardware photo or a hardware reading:
the only transport wired up today is the simulated device.
"""
import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse

MAX_BODY_BYTES = 16384

PAGE = """<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Smart Voice Earring</title>
<link rel="manifest" href="/manifest.json">
<style>body{margin:0;background:#0b0b10;color:#f2f2f5;font-family:system-ui}
main{max-width:520px;margin:auto;padding:24px}h1{font-size:22px}
.card{background:#16161f;border:1px solid #262633;border-radius:18px;
padding:18px;margin:14px 0}.row{display:flex;justify-content:space-between;
gap:12px;padding:4px 0}.row span:last-child{text-align:right}
.dot{width:10px;height:10px;border-radius:50%;background:#e5484d;display:inline-block}
.on{background:#30a46c}button{background:#7c5cff;color:#fff;border:0;
border-radius:12px;padding:12px 18px;font-size:16px}input{width:100%;
padding:12px;border-radius:12px;border:1px solid #333;background:#0f0f16;
color:#fff;margin:8px 0;box-sizing:border-box}.muted{color:#9a9aad}
.badge{display:inline-block;border:1px solid #3a3a4d;border-radius:999px;
padding:4px 10px;font-size:13px;color:#c9c9d6}</style>
</head><body><main><h1>Smart Voice Earring</h1>
<p><span class="badge">Visible, no camera</span>
<span class="badge">Simulated device — no hardware yet</span></p>
<div class="card">
<div class="row"><span>Ear Ruby (speaker)</span><span id="ear">—</span></div>
<div class="row"><span>Mouth-side microphone</span><span id="lip">—</span></div>
<div class="row"><span>Battery (simulated)</span><span id="bat">—</span></div>
<div class="row"><span>Microphone</span><span id="mic">—</span></div>
<div class="row"><span>Assistant</span><span id="state">—</span></div>
<div class="row"><span>Private mode</span><span id="priv">—</span></div></div>
<div class="card">
<input id="msg" placeholder='Say "beru", then ask…'>
<button onclick="send()">Send</button>
<p id="reply"></p>
<p class="muted">Text mode. Wake with "beru", stop with "end".
Arabic/Tunisian, English and French questions are accepted; live
speech-to-text accuracy is not proven yet.</p></div>
<div class="card"><div class="row"><span>Private mode (mic hard-off)</span>
<button onclick="privacy()">Toggle</button></div>
<div class="row"><span>Conversation history</span>
<button onclick="del()">Delete</button></div>
<p class="muted">Audio is never stored by this app. Voiceprint is
experimental, not authentication.</p></div>
</main><script>
async function refresh(){let s=await(await fetch('/api/status')).json();
let dev=s.device&&(s.device.device||s.device);
let connected=!!(dev&&dev.connected);
let label=connected?'connected (simulated)':'not connected';
ear.textContent=label;lip.textContent=label;
bat.textContent=connected?(dev.battery_percent+'%'):'—';
mic.innerHTML='<span class="dot '+(s.mic_active?'on':'')+'"></span> '+(s.mic_active?'ACTIVE':'off');
state.textContent=s.state;
priv.textContent=s.privacy.private_mode?'ON — mic off':'off';}
async function send(){let r=await(await fetch('/api/chat',{method:'POST',
headers:{'Content-Type':'application/json'},body:JSON.stringify({text:msg.value})})).json();
reply.textContent=r.reply||'(no reply — say beru first)';refresh();}
async function privacy(){await fetch('/api/privacy',{method:'POST'});refresh();}
async function del(){await fetch('/api/history',{method:'DELETE'});reply.textContent='History deleted.';}
refresh();setInterval(refresh,3000);
if('serviceWorker' in navigator)navigator.serviceWorker.register('/sw.js');
</script></body></html>"""

MANIFEST = {"name": "Smart Voice Earring", "short_name": "Smart Voice Earring",
            "display": "standalone", "background_color": "#0b0b10",
            "theme_color": "#0b0b10", "start_url": "/"}
SW = "self.addEventListener('fetch',e=>{});"


def make_handler(assistant):
    lock = threading.Lock()

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def _send(self, body, content_type, code=200):
            self.send_response(code)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def _json(self, obj, code=200):
            self._send(json.dumps(obj, ensure_ascii=False,
                                  default=str).encode(),
                       "application/json", code)

        @property
        def _path(self):
            return urlparse(self.path).path

        def do_GET(self):
            if self._path == "/":
                self._send(PAGE.encode(), "text/html; charset=utf-8")
            elif self._path == "/manifest.json":
                self._json(MANIFEST)
            elif self._path == "/sw.js":
                self._send(SW.encode(), "application/javascript")
            elif self._path == "/api/status":
                with lock:
                    self._json(assistant.status())
            elif self._path == "/api/history":
                with lock:
                    self._json({"history":
                                assistant.ai.conversation.export()})
            else:
                self._json({"error": "not found"}, 404)

        def _read_json(self):
            try:
                length = int(self.headers.get("Content-Length") or 0)
            except ValueError:
                return None
            if length < 0 or length > MAX_BODY_BYTES:
                return None
            raw = self.rfile.read(length) if length else b"{}"
            try:
                data = json.loads(raw or b"{}")
            except ValueError:
                return None
            return data if isinstance(data, dict) else None

        def do_POST(self):
            data = self._read_json()
            if data is None:
                return self._json({"error": "bad request body"}, 400)
            if self._path == "/api/chat":
                text = data.get("text", "")
                if not isinstance(text, str):
                    return self._json({"error": "text must be a string"}, 400)
                with lock:
                    reply = assistant.handle_text(text[:2000])
                    self._json({"reply": reply,
                                "state": assistant.state.name})
            elif self._path == "/api/privacy":
                with lock:
                    enabled = not assistant.privacy.private_mode
                    self._json(assistant.set_private_mode(enabled))
            else:
                self._json({"error": "not found"}, 404)

        def do_DELETE(self):
            if self._path == "/api/history":
                with lock:
                    self._json({"deleted": assistant.ai.clear_context()})
            else:
                self._json({"error": "not found"}, 404)
    return Handler


def serve(assistant, host="127.0.0.1", port=8766):
    server = ThreadingHTTPServer((host, port), make_handler(assistant))
    print("Dashboard: http://%s:%d" % (host, port))
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nDashboard stopped.")
    finally:
        server.server_close()
