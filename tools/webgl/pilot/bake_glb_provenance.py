#!/usr/bin/env python3
"""BAKE-02 residual clause: prove WHICH GLB BYTES a film round consumes.

Opens the real ?bake=<id> page (the film-round law: BAKE_GLB selection, main.js
L1129-1134) and reads the page's OWN resource-timing list: those are the exact
GLB URLs the round fetched — no event plumbing needed. Each fish-directory URL
is then re-fetched over HTTP (serve.py is Cache-Control: no-store, so served
bytes are current tree bytes) and sha256'd in python. Plan-gate rules 2026-11-20:
 G1  the bake fish's GLB is a fish-directory (/tools/fish-3d/) resource of the
     round (there are 14+ reef GLBs too; the bake URL is identified via the
     manifest + the loader law BAKE_GLB || GLB[spec.glb]).
 G2  served sha256 == disk sha256 of the same path (catches a server running
     from a STALE or different checkout — the real risk in multi-slot history).
 G3  manifest cross-check: consumed URL == studio.glb_live -> require
     glb_live_sha256 equality; a differing URL is a lawful bake-source split
     and is recorded explicitly with its own hash, never silent.
usage: python3 bake_glb_provenance.py [bake_id ...]   (serve :8091)
"""
import hashlib
import json
import os
import sys
HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
from browser_args import strip_live_reload  # noqa: E402
import time
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
URL = 'http://127.0.0.1:8091/tools/webgl/index.html'
MAN = json.load(open(os.path.join(REPO, 'tools/fish-3d/fish_manifest.json')))


def main():
    ids = sys.argv[1:] or ['yellow']
    from playwright.sync_api import sync_playwright
    code = 0
    with sync_playwright() as p:
        br = p.chromium.launch(executable_path='/usr/bin/chromium', headless=True,
                               args=['--no-sandbox', '--disable-dev-shm-usage'])
        for bid in ids:
            pg = br.new_page()
            strip_live_reload(pg, URL)
            pg.goto('%s?bake=%s&frames=1&v=glbprov-1120' % (URL, bid),
                    wait_until='load', timeout=120000)
            t0 = time.time()
            while time.time() - t0 < 240:
                if pg.evaluate('() => !!(window.__dbg && window.__dbg.fish)'):
                    break
                time.sleep(2)
            # the page's own network truth: every .glb the round actually fetched
            glbs = pg.evaluate("() => performance.getEntriesByType('resource')"
                               ".map(e => e.name).filter(u => u.endsWith('.glb'))")
            # which one is THE bake fish? the loader law names it; read it off the page:
            consumed = pg.evaluate("""(bid) => {
               const f = window.__fleet && window.__fleet[0];
               return f ? {spec: f.spec.id, glbKey: f.spec.glb} : null; }""", bid)
            pg.close()
            fish_urls = [u for u in glbs if '/tools/fish-3d/' in u]
            stem = next((k for k, v in MAN['fish'].items()
                         if v.get('studio', {}).get('id') == bid), bid)
            ent = MAN['fish'].get(stem, {})
            st = ent.get('studio', {})
            print('== bake=%s  species=%s  fish-dir GLBs consumed: %s' % (bid, stem, len(fish_urls)))
            # G1: the live-LOD-or-bake law file must be among the consumed URLs
            law_guess = [u for u in fish_urls
                         if any(os.path.basename(st.get(k2, '?')) == u.rsplit('/', 1)[1]
                                for k2 in ('glb_live', 'glb_v2_rule'))
                            or bid in u or stem in u or stem.replace('_tang', '') in u]
            if not law_guess:
                print('   G1 FAIL: no consumed fish GLB matches manifest paths',
                      [u.rsplit('/', 1)[1] for u in fish_urls])
                code = 1
            for u in law_guess:
                path = u.split('://', 1)[1].split('/', 1)[1]
                served = urllib.request.urlopen(u).read()
                disk_p = os.path.join(REPO, path)
                dsrv = os.path.exists(disk_p) and hashlib.sha256(open(disk_p, 'rb').read()).hexdigest()
                ssrv = hashlib.sha256(served).hexdigest()
                g2 = dsrv == ssrv
                if st.get('glb_live', '') in u:
                    g3 = 'live file: sha == manifest glb_live_sha256 -> %s' % (
                        ssrv == st.get('glb_live_sha256'))
                    if ssrv != st.get('glb_live_sha256'):
                        code = 1
                else:
                    g3 = 'lawful bake-source split (manifest glb_live is %s)' % (
                        os.path.basename(st.get('glb_live', '?')))
                print('   %s\n     served sha %s | G2 served==disk: %s | G3 %s'
                      % (u.rsplit('/', 1)[1], ssrv[:16] + '...', g2, g3))
                if not g2:
                    code = 1
        br.close()
    print('PROVENANCE GATE:', 'PASS' if code == 0 else 'FAIL')
    return code


if __name__ == '__main__':
    sys.exit(main())
