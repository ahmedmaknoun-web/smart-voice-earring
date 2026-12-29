"""Phone dashboard (V3): local PWA, minimalist premium dark UI.

Stdlib HTTP server bound to 127.0.0.1. Dashboard: Ear/Lip connection,
battery, mic state, assistant state, language, privacy, history + delete.
This is the Phone Brain UI prototype; a native app is a later phase.
"""
import json
from http.server import BaseHTTPRequestHandler, HTTPServer

PAGE = """<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Smart Voice Earring</title>
<link rel="manifest" href="/manifest.json">
<style>body{margin:0;background:#0b0b10;color:#f2f2f5;font-family:system-ui}
main{max-width:520px;margin:auto;padding:24px}h1{font-size:22px}
.card{background:#16161f;border:1px solid #262633;border-radius:18px;
padding:18px;margin:14px 0}.row{display:flex;justify-content:space-between}
.dot{width:10px;height:10px;border-radius:50%;background:#e5484d;display:inline-block}
.on{background:#30a46c}button{background:#7c5cff;color:#fff;border:0;
border-radius:12px;padding:12px 18px;font-size:16px}input,select{width:100%;
padding:12px;border-radius:12px;border:1px solid #333;background:#0f0f16;
color:#fff;margin:8px 0;box-sizing:border-box}.muted{color:#9a9aad}</style>
</head><body><main><h1>💎 Smart Voice Earring</h1>
<div class="card"><div class="row"><span>Ear Ruby</span><span id="ear">—</span></div>
<div class="row"><span>Lip Microphone</span><span id="lip">—</span></div>
<div class="row"><span>Battery</span><span id="bat">—</span></div>
<div class="row"><span>Microphone</span><span id="mic">—</span></div>
<div class="row"><span>Assistant</span><span id="state">—</span></div></div>
<div class="card"><label>Language</label><select id="lang">
<option value="auto">Auto (Arabic/English)</option><option value="ar-TN">Tunisian Arabic</option>
<option value="en-US">English</option><option value="fr-FR">Français</option></select>
<input id="msg" placeholder='Say "beru", then ask…'><button onclick="send()">Send</button>
<p id="reply"></p></div>
<div class="card"><div class="row"><span>Private mode</span>
<button onclick="privacy()">Toggle</button></div>
<div class="row"><span>Conversation history</span>
<button onclick="del()">Delete</button></div>
<p class="muted">Audio is never stored. Voiceprint is experimental, not authentication.</p></div>
</main><script>
async function refresh(){let s=await(await fetch('/api/status')).json();
ear.textContent=s.device?'connected (simulated)':'not connected';
lip.textContent=s.device?'connected (simulated)':'not connected';
bat.textContent=s.device?((s.device.device||s.device).battery_percent+'%'):'—';
mic.innerHTML='<span class="dot '+(s.mic_active?'on':'')+'"></span> '+(s.mic_active?'ACTIVE':'off');
state.textContent=s.state;}
async function send(){let r=await(await fetch('/api/chat',{method:'POST',
headers:{'Content-Type':'application/json'},body:JSON.stringify({text:msg.value})})).json();
reply.textContent=r.reply||'(no reply — say beru first)';refresh();}
async function privacy(){await fetch('/api/privacy',{method:'POST'});refresh();}
async function del(){await fetch('/api/history',{method:'DELETE'});reply.textContent='History deleted.';}
refresh();setInterval(refresh,3000);
if('serviceWorker' in navigator)navigator.serviceWorker.register('/sw.js');
</script></body></html>"""

MANIFEST = {"name": "Smart Voice Earring", "short_name": "Beru",
            "display": "standalone", "background_color": "#0b0b10",
            "theme_color": "#0b0b10", "start_url": "/"}
SW = "self.addEventListener('fetch',e=>{});"


def make_handler(assistant):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def _json(self, obj, code=200):
            body = json.dumps(obj, ensure_ascii=False).encode()
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            if self.path == "/":
                body = PAGE.encode()
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
            elif self.path == "/manifest.json":
                self._json(MANIFEST)
            elif self.path == "/sw.js":
                body = SW.encode()
                self.send_response(200)
                self.send_header("Content-Type", "application/javascript")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
            elif self.path == "/api/status":
                self._json(assistant.status())
            elif self.path == "/api/history":
                self._json({"history": assistant.ai.conversation.export()})
            else:
                self._json({"error": "not found"}, 404)

        def do_POST(self):
            length = int(self.headers.get("Content-Length") or 0)
            raw = self.rfile.read(length) if length else b"{}"
            try:
                data = json.loads(raw or b"{}")
            except ValueError:
                return self._json({"error": "bad json"}, 400)
            if self.path == "/api/chat":
                reply = assistant.handle_text(str(data.get("text", ""))[:2000])
                self._json({"reply": reply, "state": assistant.state.name})
            elif self.path == "/api/privacy":
                assistant.privacy.private_mode = \
                    not assistant.privacy.private_mode
                self._json(assistant.privacy.status())
            else:
                self._json({"error": "not found"}, 404)

        def do_DELETE(self):
            if self.path == "/api/history":
                self._json({"deleted": assistant.ai.clear_context()})
            else:
                self._json({"error": "not found"}, 404)
    return Handler


def serve(assistant, host="127.0.0.1", port=8766):
    server = HTTPServer((host, port), make_handler(assistant))
    print("Dashboard: http://%s:%d" % (host, port))
    server.serve_forever()
