#!/usr/bin/env python3
"""Tiny web server for tools/sim/web with COOP/COEP headers so brs-engine can
use SharedArrayBuffer (cross-origin isolation).

Auto-reload: watches aquarium.zip and sends an SSE reload event so the page
re-runs with the latest package. With --build, also watches repo
source/components/images/manifest and runs tools/package.py (debounced) so the
zip stays current.

Usage:
  python tools/sim/web/server.py [port] [directory] [--build]
  python tools/sim/web/server.py --build
  python tools/sim/web/server.py --selftest [directory]
"""
import http.server
import json
import os
import re
import ssl
import subprocess
import sys
import tempfile
import threading
import time
import urllib.parse
from functools import partial

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PACKAGE_PY = os.path.join(ROOT, "tools", "package.py")
BUILD_WATCH = ["source", "components", "images", "manifest"]
BUILD_IGNORE_DIRS = {".git", "node_modules", "dist", "__pycache__", ".venv", "shots"}
BUILD_IGNORE_EXT = {".pyc", ".pyo", ".swp", ".tmp"}

# Serve-time fix for brs-engine roCompositor.drawSprites() over-compositing bug:
# upstream blits this.canvas to destBitmap inside each z-layer loop without
# clearing this.canvas, re-compositing low-z semi-transparent sprites (caustics,
# fish shadows, seagrass shadows) ~15-20x per frame instead of once like real
# Roku roCompositor.
_COMPOSITOR_PATCH_MARKER = b"/*aquarium-single-pass-compositor*/"
_DRAW_SPRITES_RE = re.compile(
    rb"drawSprites\(\)\{if\(this\.clearPreviousSpriteDraws\(\),this\.destBitmap\)\{"
    rb"this\.destBitmap\.drawImageToContext\(this\.canvas,0,0\);"
    rb"(?P<keys_decl>let (?P<keys>[A-Za-z_$][\w$]*)=\[\.\.\.this\.sprites\.keys\(\)\]\.sort\(\([^)]+\)=>[^)]+\);)"
    rb"for\(const (?P<z>[A-Za-z_$][\w$]*) of (?P=keys)\)\{"
    rb"const (?P<list>[A-Za-z_$][\w$]*)=this\.sprites\.get\((?P=z)\);"
    rb"if\((?P=list)\)\{"
    rb"(?P<inner>for\(const (?P<sp>[A-Za-z_$][\w$]*) of (?P=list)\)"
    rb"(?P=sp)\.visible\(\)&&\([A-Za-z_$][\w$]*\(this,(?P=sp)\.getRegionObject\(\),(?P=sp)\.getPosX\(\),(?P=sp)\.getPosY\(\)\),this\.previousSpriteDraws\.push\((?P=sp)\.getRect\(\)\)\));"
    rb"this\.destBitmap\?\.drawImageToContext\(this\.canvas,0,0\)\}\}\}\}"
)


def _single_pass_draw_sprites(m):
    keys_decl = m.group("keys_decl")
    keys = m.group("keys")
    z = m.group("z")
    lst = m.group("list")
    inner = m.group("inner")
    return (
        b"drawSprites(){" + _COMPOSITOR_PATCH_MARKER +
        b"const _hadPrev=this.previousSpriteDraws.length>0;"
        b"if(this.clearPreviousSpriteDraws(),this.destBitmap){"
        b"_hadPrev&&this.rgbaBackground&&("
        b"this.destBitmap.drawImageToContext(this.canvas,0,0),"
        b"this.context.clearRect(0,0,this.canvas.width,this.canvas.height));" +
        keys_decl +
        b"for(const " + z + b" of " + keys + b"){"
        b"const " + lst + b"=this.sprites.get(" + z + b");"
        b"if(" + lst + b"){" + inner + b"}"
        b"}"
        b"this.previousSpriteDraws.length>0&&this.destBitmap.drawImageToContext(this.canvas,0,0)"
        b"}}"
    )


def patch_brs_worker(body):
    """Apply single-pass roCompositor.drawSprites() fix to brs.worker.js bytes.

    Returns (patched_bytes, status) where status is 'patched' or 'already-patched'.
    Raises ValueError loudly if upstream brs.worker.js no longer matches.
    """
    if _COMPOSITOR_PATCH_MARKER in body:
        return body, "already-patched"
    patched, count = _DRAW_SPRITES_RE.subn(_single_pass_draw_sprites, body)
    if count != 1:
        raise ValueError(
            "brs.worker.js roCompositor.drawSprites() pattern matched %d times "
            "(expected 1); upstream brs-engine bundle changed — update "
            "tools/sim/web/server.py" % count
        )
    return patched, "patched"


def _run_selftest(directory):
    """Verify serve-time compositor patch on synthetic, behavioral, and local worker."""
    sample = (
        b"class yp{clearPreviousSpriteDraws(){"
        b"let e=this.context,t=this.rgbaBackground?this.rgbaBackground:0;"
        b"if(e.clearRect(0,0,this.canvas.width,this.canvas.height),0!==t){"
        b"e.fillStyle=t;for(const t of this.previousSpriteDraws)e.fillRect(t.x,t.y,t.width,t.height)"
        b"}this.previousSpriteDraws=[]}"
        b"drawSprites(){if(this.clearPreviousSpriteDraws(),this.destBitmap){"
        b"this.destBitmap.drawImageToContext(this.canvas,0,0);"
        b"let e=[...this.sprites.keys()].sort((e,t)=>e-t);"
        b"for(const t of e){const e=this.sprites.get(t);if(e){"
        b"for(const t of e)t.visible()&&(Rp(this,t.getRegionObject(),t.getPosX(),t.getPosY()),"
        b"this.previousSpriteDraws.push(t.getRect()));"
        b"this.destBitmap?.drawImageToContext(this.canvas,0,0)}}}}}"
    )
    patched, status = patch_brs_worker(sample)
    assert status == "patched", f"expected patched, got {status}"
    assert _COMPOSITOR_PATCH_MARKER in patched
    # Idempotency
    patched2, status2 = patch_brs_worker(patched)
    assert status2 == "already-patched" and patched2 == patched
    # Fail-loud on upstream drift
    try:
        patch_brs_worker(b"class yp{drawSprites(){/*unknown*/}}")
    except ValueError:
        pass
    else:
        raise AssertionError("expected ValueError on drifted drawSprites()")

    # Behavioral check via node (if available): verify 1 blit/frame, z-order,
    # opaque/semi-transparent single-pass, and rgbaBackground dirty-rect erase.
    js_harness = (
        patched.decode("utf-8") + "\n"
        "const ops = [];\n"
        "function Rp(comp, reg, x, y) { ops.push(['draw', reg, x, y]); }\n"
        "function mkSprite(name, vis=true, rect={x:0,y:0,width:10,height:10}) {\n"
        "  return { visible: () => vis, getRegionObject: () => name, getPosX: () => rect.x, getPosY: () => rect.y, getRect: () => rect };\n"
        "}\n"
        "const comp = new yp();\n"
        "comp.canvas = { width: 1280, height: 720 };\n"
        "comp.context = {\n"
        "  clearRect: (x,y,w,h) => ops.push(['clear', x, y, w, h]),\n"
        "  fillRect: (x,y,w,h) => ops.push(['fill', comp.context.fillStyle, x, y, w, h]),\n"
        "};\n"
        "comp.previousSpriteDraws = [];\n"
        "comp.destBitmap = { drawImageToContext: (c,x,y) => ops.push(['blit', x, y]) };\n"
        "comp.rgbaBackground = 0;\n"
        "comp.sprites = new Map([\n"
        "  [16, [mkSprite('caustic_b')]],\n"
        "  [6,  [mkSprite('caustic_a')]],\n"
        "  [25, [mkSprite('fish_near'), mkSprite('hidden', false)]],\n"
        "  [7,  [mkSprite('fish_shadow')]],\n"
        "  [0,  [mkSprite('bg_reef')]],\n"
        "]);\n"
        "// Frame 1 (rgbaBackground=0): 5 z-layers -> MUST blit ONCE, in ascending z-order\n"
        "comp.drawSprites();\n"
        "const blits1 = ops.filter(o => o[0] === 'blit').length;\n"
        "const draws1 = ops.filter(o => o[0] === 'draw').map(o => o[1]);\n"
        "if (blits1 !== 1) throw new Error('expected 1 blit for 5 z-layers, got ' + blits1);\n"
        "if (draws1.join(',') !== 'bg_reef,caustic_a,fish_shadow,caustic_b,fish_near') throw new Error('bad z-order: ' + draws1);\n"
        "// Frame 2 (rgbaBackground=0x000000FF): erase prev rects -> blit -> clearRect -> draw -> single blit\n"
        "ops.length = 0;\n"
        "comp.rgbaBackground = 0x000000FF;\n"
        "comp.drawSprites();\n"
        "const firstBlit = ops.findIndex(o => o[0] === 'blit');\n"
        "const clearAfterErase = ops.findIndex((o, i) => i > firstBlit && o[0] === 'clear');\n"
        "const firstDraw = ops.findIndex(o => o[0] === 'draw');\n"
        "const blits2 = ops.filter(o => o[0] === 'blit').length;\n"
        "if (blits2 !== 2 || !(firstBlit > 0 && clearAfterErase > firstBlit && firstDraw > clearAfterErase)) {\n"
        "  throw new Error('bad rgbaBackground erase sequence: ' + JSON.stringify(ops));\n"
        "}\n"
        "// Frame 3 (0 visible sprites, rgbaBackground=0): 0 blits\n"
        "ops.length = 0;\n"
        "comp.rgbaBackground = 0;\n"
        "comp.sprites = new Map([[0, [mkSprite('h', false)]]]);\n"
        "comp.drawSprites();\n"
        "if (ops.filter(o => o[0] === 'blit').length !== 0) throw new Error('expected 0 blits when empty');\n"
        "console.log('node-behavioral: PASS');\n"
    )
    r = subprocess.run(["node", "-e", js_harness], capture_output=True, text=True, timeout=15)
    if r.returncode != 0:
        raise RuntimeError("node behavioral test failed:\n" + (r.stderr or r.stdout))

    worker_path = os.path.join(directory, "lib", "brs.worker.js")
    if os.path.isfile(worker_path):
        with open(worker_path, "rb") as f:
            raw = f.read()
        w_patched, w_status = patch_brs_worker(raw)
        with tempfile.NamedTemporaryFile(suffix=".js", delete=False) as tf:
            tf.write(w_patched)
            tmp_js = tf.name
        try:
            chk = subprocess.run(["node", "--check", tmp_js], capture_output=True, text=True, timeout=15)
            if chk.returncode != 0:
                raise RuntimeError("node --check failed on patched brs.worker.js:\n" + chk.stderr)
        finally:
            try:
                os.unlink(tmp_js)
            except OSError:
                pass
        print("[selftest] PASS (synthetic + node behavioral + real brs.worker.js %s, %d bytes)" % (w_status, len(w_patched)))
    else:
        print("[selftest] PASS (synthetic + node behavioral; no local lib/brs.worker.js in %s)" % directory)
    return 0


class ReloadBus:
    def __init__(self):
        self._cv = threading.Condition()
        self.version = 0

    def bump(self, reason="change"):
        with self._cv:
            self.version += 1
            v = self.version
            self._cv.notify_all()
        print("[live-reload] #%d (%s)" % (v, reason))

    def wait(self, last, timeout=25):
        with self._cv:
            if self.version == last:
                self._cv.wait(timeout=timeout)
            return self.version


BUS = ReloadBus()


def _max_mtime(paths, ignore_dirs=None, ignore_ext=None):
    ignore_dirs = ignore_dirs or set()
    ignore_ext = ignore_ext or set()
    mt = 0.0
    for p in paths:
        if not os.path.exists(p):
            continue
        if os.path.isfile(p):
            try:
                mt = max(mt, os.path.getmtime(p))
            except OSError:
                pass
            continue
        for d, dirs, files in os.walk(p):
            dirs[:] = [x for x in dirs if x not in ignore_dirs]
            for f in files:
                _, ext = os.path.splitext(f)
                if ext.lower() in ignore_ext:
                    continue
                try:
                    mt = max(mt, os.path.getmtime(os.path.join(d, f)))
                except OSError:
                    pass
    return mt


def _watch_zip(zip_path):
    last = 0.0
    while True:
        try:
            mt = os.path.getmtime(zip_path) if os.path.exists(zip_path) else 0.0
            if last and mt and mt != last:
                BUS.bump("aquarium.zip updated")
            last = mt
        except Exception as e:
            print("[live-reload] zip watch:", e)
        time.sleep(0.8)


def _watch_and_build(zip_path):
    src_paths = [os.path.join(ROOT, p) for p in BUILD_WATCH]
    last_src = _max_mtime(src_paths, BUILD_IGNORE_DIRS, BUILD_IGNORE_EXT)
    pending = 0.0
    building = False
    while True:
        try:
            cur = _max_mtime(src_paths, BUILD_IGNORE_DIRS, BUILD_IGNORE_EXT)
            if cur > last_src:
                last_src = cur
                pending = time.time()
            if pending and not building and (time.time() - pending) >= 0.6:
                building = True
                pending = 0.0
                print("[live-reload] rebuilding dist/aquarium.zip ...")
                r = subprocess.run(
                    [sys.executable, PACKAGE_PY, "--sim"],
                    cwd=ROOT,
                    capture_output=True,
                    text=True,
                    timeout=300,
                )
                if r.returncode == 0:
                    tail = (r.stdout or "").strip().splitlines()
                    print("[live-reload] build ok:", tail[-1] if tail else "ok")
                    # package.py syncs sim/web zip; zip watcher will bump, but
                    # force a bump too in case mtimes don't flip.
                    BUS.bump("package rebuilt")
                else:
                    msg = (r.stderr or r.stdout or "build failed")[-800:]
                    print("[live-reload] build failed:\n" + msg)
                building = False
        except Exception as e:
            building = False
            pending = 0.0
            print("[live-reload] build watch:", e)
        time.sleep(0.8)


class Handler(http.server.SimpleHTTPRequestHandler):
    _INJECT = (
        b'<script>(function(){var v=0,es=null;'
        b'function go(){if(es)try{es.close()}catch(e){};'
        b'es=new EventSource("/__reload__");'
        b'es.onmessage=function(e){try{var n=+JSON.parse(e.data).v||0;'
        b'if(v&&n>v){console.log("[live-reload] reloading #"+n);location.reload();}'
        b'v=n;}catch(x){}};'
        b'es.onerror=function(){try{es.close()}catch(e){};setTimeout(go,1500);};'
        b'}go();})();</script>'
    )

    def end_headers(self):
        self.send_header("Cross-Origin-Opener-Policy", "same-origin")
        self.send_header("Cross-Origin-Embedder-Policy", "require-corp")
        self.send_header("Cross-Origin-Resource-Policy", "same-origin")
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def do_GET(self):
        if self.path == "/__reload__":
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
            self.send_header("Cache-Control", "no-cache")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()
            last = BUS.version
            try:
                self.wfile.write(("data: %s\n\n" % json.dumps({"v": last})).encode())
                self.wfile.flush()
                while True:
                    last = BUS.wait(last, timeout=25)
                    self.wfile.write(("data: %s\n\n" % json.dumps({"v": last})).encode())
                    self.wfile.flush()
            except Exception:
                return
        url_path = urllib.parse.urlsplit(self.path).path
        if url_path == "/lib/brs.worker.js" or url_path.endswith("/brs.worker.js"):
            fs_path = self.translate_path(url_path)
            if os.path.isfile(fs_path):
                with open(fs_path, "rb") as f:
                    raw = f.read()
                try:
                    body, status = patch_brs_worker(raw)
                except ValueError as exc:
                    msg = "[compositor-patch] ERROR: %s\n" % exc
                    sys.stderr.write(msg)
                    sys.stderr.flush()
                    err = msg.encode("utf-8")
                    self.send_response(500)
                    self.send_header("Content-Type", "text/plain; charset=utf-8")
                    self.send_header("Content-Length", str(len(err)))
                    self.end_headers()
                    self.wfile.write(err)
                    return
                self.send_response(200)
                self.send_header("Content-Type", "application/javascript; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.send_header("X-Compositor-Patch", status)
                self.end_headers()
                self.wfile.write(body)
                return
        if self.path in ("/", "/index.html"):
            path = os.path.join(self.directory, "index.html")
            try:
                with open(path, "rb") as f:
                    body = f.read()
                if b"</body>" in body:
                    body = body.replace(b"</body>", self._INJECT + b"</body>", 1)
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
            except Exception:
                super().do_GET()
            return
        super().do_GET()

    def log_message(self, format, *args):
        # SSE long-polls are noisy; keep other requests visible
        if "/__reload__" in (args[0] if args else ""):
            return
        super().log_message(format, *args)


if __name__ == "__main__":
    argv = sys.argv[1:]
    selftest = False
    if "--selftest" in argv:
        selftest = True
        argv = [a for a in argv if a != "--selftest"]
    watch_build = False
    if "--build" in argv:
        watch_build = True
        argv = [a for a in argv if a != "--build"]
    port = int(argv[0]) if len(argv) > 0 and argv[0].isdigit() else 8665
    directory = argv[1] if len(argv) > 1 else (argv[0] if len(argv) == 1 and not argv[0].isdigit() else "tools/sim/web")
    if not os.path.isabs(directory):
        directory = os.path.join(ROOT, directory) if not os.path.exists(directory) else os.path.abspath(directory)
    if selftest:
        sys.exit(_run_selftest(directory))
    worker_path = os.path.join(directory, "lib", "brs.worker.js")
    if os.path.isfile(worker_path):
        try:
            with open(worker_path, "rb") as _wf:
                _, _wstatus = patch_brs_worker(_wf.read())
            print("[compositor-patch] verified %s (%s on serve)" % (worker_path, _wstatus))
        except ValueError as _exc:
            sys.stderr.write("[compositor-patch] ERROR: %s\n" % _exc)
            sys.stderr.flush()
    zip_path = os.path.join(directory, "aquarium.zip")
    Handler.extensions_map.update({".wasm": "application/wasm"})
    handler = partial(Handler, directory=directory)
    server = http.server.ThreadingHTTPServer(("0.0.0.0", port), handler)

    cert = os.path.join(directory, "certs", "cert.pem")
    key = os.path.join(directory, "certs", "key.pem")
    scheme = "http"
    if os.path.isfile(cert) and os.path.isfile(key):
        ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        ctx.load_cert_chain(cert, key)
        server.socket = ctx.wrap_socket(server.socket, server_side=True)
        scheme = "https"

    threading.Thread(target=_watch_zip, args=(zip_path,), daemon=True).start()
    if watch_build:
        threading.Thread(target=_watch_and_build, args=(zip_path,), daemon=True).start()
        print("[live-reload] watching source/components/images/manifest -> auto package.py")
    print("serving %s on %s://127.0.0.1:%d/ (Ctrl+C to stop)" % (directory, scheme, port))
    print("[live-reload] watching %s" % zip_path)
    # build identity (ROKU-04): name the checkout + the exact zip served, so a
    # stale server fails loud against the log's zip sha claim.
    sys.path.insert(0, os.path.join(os.path.abspath(os.path.dirname(__file__)),
                                    '..', '..', '..', 'tools', 'webgl'))
    from identity import git_identity, dirty_note, file_sha8
    print("[identity] checkout %s%s  zip sha256:%s"
          % (git_identity(directory), dirty_note(directory), file_sha8(zip_path)))
    server.serve_forever()

