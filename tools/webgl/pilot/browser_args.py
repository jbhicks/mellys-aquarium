#!/usr/bin/env python3
"""browser_args.py - shared Chromium WebGL launch flags for studio browser probes.

Default (software, deterministic cross-host): SwiftShader ANGLE flags identical
to the standing probe baseline.
Opt-in hardware GPU (--gpu or AQUARIUM_WEBGL_GPU=1): ANGLE hardware backend
(--use-angle=d3d11 on Windows, --use-angle=metal on macOS, --use-angle=vulkan
on Linux) with --ignore-gpu-blocklist and no SwiftShader override.

Pure stdlib; zero browser or imaging imports so --selftest and CLI --help work
in any Python environment.

Usage:
    python tools/webgl/pilot/browser_args.py [--gpu]
    python tools/webgl/pilot/browser_args.py --selftest
"""
import argparse
import ast
import os
import re
import sys

ENV_VAR = "AQUARIUM_WEBGL_GPU"

BASE_ARGS = (
    "--no-sandbox",
    "--disable-dev-shm-usage",
    "--use-gl=angle",
)

SWIFTSHADER_ARGS = BASE_ARGS + (
    "--use-angle=swiftshader",
    "--enable-unsafe-swiftshader",
)

GPU_HELP = (
    "opt-in hardware-accelerated WebGL via ANGLE (also enabled by %s=1); "
    "default stays deterministic SwiftShader software rendering" % ENV_VAR
)

_TRUTHY = frozenset({"1", "true", "yes", "on"})
_FALSY = frozenset({"", "0", "false", "no", "off"})

_ALLOWED_IMPORTS = frozenset({"argparse", "ast", "os", "re", "sys"})


def env_gpu_enabled(env=None):
    """Return True iff AQUARIUM_WEBGL_GPU is set to a truthy toggle."""
    mapping = os.environ if env is None else env
    raw = str(mapping.get(ENV_VAR, "")).strip().lower()
    if raw in _TRUTHY:
        return True
    if raw in _FALSY:
        return False
    return False


def gpu_enabled(gpu=False, env=None):
    """Return True if --gpu was requested OR AQUARIUM_WEBGL_GPU is truthy."""
    return bool(gpu) or env_gpu_enabled(env=env)


def hardware_angle_backend(platform=None):
    """Platform-appropriate ANGLE hardware backend flag value."""
    plat = sys.platform if platform is None else platform
    if plat.startswith("win"):
        return "d3d11"
    if plat == "darwin":
        return "metal"
    return "vulkan"


def chromium_args(gpu=False, platform=None, env=None):
    """Return Chromium launch args list (fresh copy).

    Default (gpu=False and AQUARIUM_WEBGL_GPU unset/0): exact SwiftShader args.
    Opt-in (gpu=True or AQUARIUM_WEBGL_GPU=1): hardware-accelerated ANGLE args.
    """
    if not gpu_enabled(gpu=gpu, env=env):
        return list(SWIFTSHADER_ARGS)
    backend = hardware_angle_backend(platform=platform)
    return list(BASE_ARGS) + [
        "--use-angle=%s" % backend,
        "--ignore-gpu-blocklist",
    ]


RELOAD_MARKER = "__webgl_reload__"


def strip_live_reload(page, url):
    """Register a Playwright route that strips serve.py's live-reload script.

    serve.py injects a `<script>...</script>` block containing `__webgl_reload__`
    into studio HTML; a bus bump then reloads every open page mid-probe. This
    handler fetches the response, removes that script block, and fulfils with
    recomputed length/encoding headers. The route pattern is a regex scoped to the HTML document URL ONLY (base with optional
    `/index.html` and optional query string) — never intercepts `.js`, `.glb`, `.png` or
    other asset requests (avoiding per-asset Python round-trips and cache disablement).
    """
    if url.endswith("*"):
        pattern = url
    else:
        base = url.split("?", 1)[0]
        if base.endswith(".html"):
            rx = r"^" + re.escape(base) + r"(\?.*)?$"
        else:
            b = base.rstrip("/")
            rx = r"^" + re.escape(b) + r"(/|/index\.html)?(\?.*)?$"
        pattern = re.compile(rx)

    def _handler(route):
        resp = route.fetch()
        try:
            body = resp.text()
        except Exception:
            # Un-decodable body: passthrough beats crashing the probe.
            route.fulfill(response=resp)
            return
        # Walk BACKWARDS to the last `<script` block that contains the marker.
        # A blind rfind would land on a later non-reload <script> tag and miss.
        start = body.rfind("<script")
        while start >= 0:
            end = body.find("</script>", start)
            if end < 0:
                break
            if RELOAD_MARKER in body[start:end + len("</script>")]:
                hdrs = {k: v for k, v in resp.headers.items()
                        if k.lower() not in ("content-length", "content-encoding",
                                             "transfer-encoding")}
                route.fulfill(status=resp.status, headers=hdrs,
                              body=body[:start] + body[end + len("</script>"):])
                return
            start = body.rfind("<script", 0, start)
        route.fulfill(response=resp)

    page.route(pattern, _handler)


def _selftest_reload_strip():
    """Pure-Python mock test of strip_live_reload: no browser, no network.

    Returns (passed, total, failure_message).
    """
    class MockResponse:
        def __init__(self, text, headers=None, status=200):
            self._text = text
            self.headers = {"content-length": "123", "content-encoding": "gzip"} if headers is None else headers
            self.status = status

        def text(self):
            if self._text is None:
                raise RuntimeError("text() boom")
            return self._text

    class MockRoute:
        def __init__(self, resp):
            self.resp = resp
            self.calls = []

        def fetch(self):
            return self.resp

        def fulfill(self, **kw):
            self.calls.append(kw)

    class MockPage:
        def __init__(self):
            self.routes = []

        def route(self, pattern, fn):
            self.routes.append((pattern, fn))

    url = "http://127.0.0.1:8091/page.html"
    reload_script = '<script>(function(){var es=new EventSource("/__webgl_reload__");})();</script>'
    product_script = "<script>var product = 1;</script>"

    # a. Reload script stripped; length/encoding headers dropped; one handler.
    page = MockPage()
    strip_live_reload(page, url)
    assert len(page.routes) == 1, "case a: expected 1 route, got %d" % len(page.routes)
    assert hasattr(page.routes[0][0], "search"), "case a: pattern not regex: %r" % (page.routes[0][0],)
    route = MockRoute(MockResponse("<html>" + reload_script + "</html>"))
    page.routes[0][1](route)
    assert len(route.calls) == 1, "case a: fulfill not called"
    kw = route.calls[0]
    assert "body" in kw, "case a: body not fulfilled"
    assert RELOAD_MARKER not in kw["body"], "case a: marker survived: %r" % kw["body"]
    assert "content-length" not in {k.lower() for k in kw.get("headers", {})}, "case a: content-length kept"
    assert "content-encoding" not in {k.lower() for k in kw.get("headers", {})}, "case a: content-encoding kept"

    # b. No marker -> response passthrough, body byte-identical.
    page = MockPage()
    strip_live_reload(page, url)
    src = "<html><body>no reload here</body></html>"
    route = MockRoute(MockResponse(src))
    page.routes[0][1](route)
    assert route.calls[0].get("response") is route.resp, "case b: not a passthrough"
    assert route.calls[0].get("body") is None, "case b: body unexpectedly rewritten"

    # c. Reload script EARLIER, product script LATER: rfind would land on the
    # wrong tag; the backwards scan must strip the reload block and keep the
    # trailing product script.
    page = MockPage()
    strip_live_reload(page, url)
    html = "<html>" + reload_script + product_script + "</html>"
    route = MockRoute(MockResponse(html))
    page.routes[0][1](route)
    assert len(route.calls) == 1 and "body" in route.calls[0], "case c: not stripped via body"
    body = route.calls[0]["body"]
    assert RELOAD_MARKER not in body, "case c: reload script survived"
    assert product_script in body, "case c: product script clobbered: %r" % body

    # d. resp.text() raises -> fallback passthrough, no crash.
    page = MockPage()
    strip_live_reload(page, url)
    route = MockRoute(MockResponse(None))
    page.routes[0][1](route)
    assert route.calls[0].get("response") is route.resp, "case d: not a passthrough"

    # e. URL scoping: directory base or .html URL matches document + query, NEVER assets.
    for u_in, should, should_not in [
        ("http://127.0.0.1:8091/tools/webgl/", ["http://127.0.0.1:8091/tools/webgl/", "http://127.0.0.1:8091/tools/webgl/?bake=1", "http://127.0.0.1:8091/tools/webgl/index.html"], ["http://127.0.0.1:8091/tools/webgl/main.js", "http://127.0.0.1:8091/tools/webgl/assets/x.glb"]),
        ("http://127.0.0.1:8091/tools/webgl/index.html", ["http://127.0.0.1:8091/tools/webgl/index.html", "http://127.0.0.1:8091/tools/webgl/index.html?bake=2"], ["http://127.0.0.1:8091/tools/webgl/index.html.js"]),
    ]:
        mp = MockPage()
        strip_live_reload(mp, u_in)
        pat = mp.routes[0][0]
        for u_ok in should:
            assert pat.match(u_ok), ("case e: should match", u_in, u_ok, pat.pattern)
        for u_no in should_not:
            assert not pat.match(u_no), ("case e: must NOT match asset", u_in, u_no, pat.pattern)
    return 5


def run_selftest():
    """Mock-test strip_live_reload (5 planted cases); prints the verdict line."""
    passed = _selftest_reload_strip()
    if passed == 5:
        print("BROWSER-RELOAD-STRIP SELFTEST PASS (%d/%d)" % (passed, passed))
        return 0
    print("BROWSER-RELOAD-STRIP SELFTEST FAIL (%d/%d)" % (passed, 5))
    return 1


def add_gpu_arg(parser):
    """Add the standard opt-in --gpu flag to an argparse.ArgumentParser."""
    parser.add_argument("--gpu", action="store_true", help=GPU_HELP)
    return parser


def selftest():
    """Verify default SwiftShader, --gpu hardware args, env toggles, and pure-stdlib imports."""
    want_sw = [
        "--no-sandbox",
        "--disable-dev-shm-usage",
        "--use-gl=angle",
        "--use-angle=swiftshader",
        "--enable-unsafe-swiftshader",
    ]

    # 1. Default = exact SwiftShader args (unset and explicit 0)
    got_default = chromium_args(gpu=False, env={})
    assert got_default == want_sw, "default mismatch: %r" % (got_default,)
    got_zero = chromium_args(gpu=False, env={ENV_VAR: "0"})
    assert got_zero == want_sw, "env=0 mismatch: %r" % (got_zero,)
    got_false = chromium_args(gpu=False, env={ENV_VAR: "false"})
    assert got_false == want_sw, "env=false mismatch: %r" % (got_false,)
    # Fresh list copy (mutating caller list cannot corrupt module state)
    got_default.append("--mutated")
    assert chromium_args(gpu=False, env={}) == want_sw, "returned list was not a fresh copy"

    # 2. --gpu hardware args per platform (no SwiftShader flags)
    for plat, backend in (("win32", "d3d11"), ("linux", "vulkan"), ("darwin", "metal")):
        hw = chromium_args(gpu=True, platform=plat, env={})
        expected = [
            "--no-sandbox",
            "--disable-dev-shm-usage",
            "--use-gl=angle",
            "--use-angle=%s" % backend,
            "--ignore-gpu-blocklist",
        ]
        assert hw == expected, "gpu=%s mismatch: %r != %r" % (plat, hw, expected)
        assert "--enable-unsafe-swiftshader" not in hw
        assert "--use-angle=swiftshader" not in hw

    # 3. Env var toggle enables hardware GPU even when gpu=False
    for val in ("1", "true", "TRUE", "yes", "on"):
        hw_env = chromium_args(gpu=False, platform="win32", env={ENV_VAR: val})
        assert "--use-angle=d3d11" in hw_env and "--ignore-gpu-blocklist" in hw_env, (
            "env=%r did not enable gpu: %r" % (val, hw_env)
        )
        assert "--enable-unsafe-swiftshader" not in hw_env

    # 4. Zero forbidden imports (strict stdlib allowlist via AST)
    src = open(os.path.abspath(__file__), encoding="utf-8").read()
    tree = ast.parse(src, filename=__file__)
    imported = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                imported.add(alias.name.split(".")[0])
        elif isinstance(node, ast.ImportFrom) and node.module:
            imported.add(node.module.split(".")[0])
    extra = imported - _ALLOWED_IMPORTS
    assert not extra, "unexpected/forbidden imports in browser_args.py: %r" % (sorted(extra),)

    print("browser_args --selftest PASS (default=swiftshader, gpu=d3d11/vulkan/metal, env=%s, imports=%s)"
          % (ENV_VAR, ",".join(sorted(imported))))
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    add_gpu_arg(ap)
    ap.add_argument("--selftest", action="store_true", help="run self-checks and exit")
    a = ap.parse_args()
    if a.selftest:
        rc = selftest()
        rc2 = run_selftest()
        return rc if rc else rc2
    print(" ".join(chromium_args(gpu=a.gpu)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
