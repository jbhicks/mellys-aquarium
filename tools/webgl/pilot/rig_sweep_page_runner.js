// rig_sweep_page_runner.js - MAIN-WORLD glue for pilot/rig_tone_sweep.js.
//
// WHY THIS EXISTS. The browse tool's page.evaluate runs in an ISOLATED world: window.__fleet is
// not visible to it (a poll read 'undef'.length === 5 and read it as five fish), and the
// document's import map does NOT apply there, so the sweep's `await import('three')` throws
// "Failed to resolve module specifier 'three'" no matter how many times the eval is re-armed.
// Only a <script> element runs in the main world, where 'three' resolves exactly as it does for
// main.js. So one injected runner does the entire job in-page: waits for the bake fish, installs
// the sweep tool as a second <script>, runs it, POSTs the JSON table to the shot sink (:8082)
// and reports state through documentElement.dataset - which the isolated world CAN read, because
// the DOM is shared even when the JS heap is not.
//
// usage (injected by the agent): /tools/webgl/pilot/rig_sweep_page_runner.js?stem=<art stem>
//   &phases=3&mixes=0.4,0.7,1.35,1.8,2.4      on a  ?bake=<id>&frames=1  page
// skin-retone probe variant: &tool=skin&rows=1.0,0.85,0.7   (rows are gammas; the probe's own
//   control is the gamma=1.0 row, and its JSON feeds the same rig_tone_sweep.py analyser, which
//   is axis-aware. Use --target <capture g> with the species' measured resample cost added.)
(async () => {
  const me = document.currentScript || { src: location.search };
  const Q = new URLSearchParams((me.src.split('?')[1] || ''));
  const stem = Q.get('stem') || 'fish';
  const phases = +(Q.get('phases') || 3);
  const set = s => { document.documentElement.dataset.rigstate = s; };
  const tool = Q.get('tool') || 'rig';
  const SPEC = { rig: ['rig_tone_sweep.js', '__rigToneSweep', '_rigsweep-', 'mixes'],
                 skin: ['skin_retone_probe.js', '__skinRetoneSweep', '_retone-', 'rows'] }[tool];
  if (!SPEC) { set('error: unknown tool ' + tool); return; }
  const [toolFile, fnName, sinkTag, listKey] = SPEC;
  const mixes = (Q.get(listKey) || Q.get('mixes') || '0.4,0.7,1.35,1.8,2.4').split(',').map(Number);
  try {
    set('waiting-fleet');
    let ok = false;
    for (let t = 0; t < 240 && !ok; t++) {          // 120 s ceiling: 28-41 MB loft GLBs stream slowly
      ok = window.__fleet && window.__fleet.length === 1;
      if (!ok) await new Promise(r => setTimeout(r, 500));
    }
    if (!ok) { set('error: bake fish never loaded (is the page ?bake=<id>&frames=1 ?)'); return; }
    set('installing-tool');
    await new Promise((res, rej) => {
      const s = document.createElement('script');
      s.src = '/tools/webgl/pilot/' + toolFile;         // classic script: top level is one assignment
      s.onload = res; s.onerror = () => rej(new Error('tool script failed to load'));
      document.head.appendChild(s);
    });
    set('sweeping');
    const res = await window[fnName](stem, phases, mixes);
    if (res && res.err) { set('error: ' + res.err); return; }
    set('posting');
    const body = 'data:application/json;base64,' +
                 btoa(unescape(encodeURIComponent(JSON.stringify(res))));
    const name = Q.get('name') || (sinkTag + stem);   // verification runs must not overwrite ladder evidence
    const r = await fetch('http://127.0.0.1:8082/shot?name=' + name, { method: 'POST', body });
    set('posted:' + r.status + ':' + res.variants.length + ' rows, ' +
        res.variants.map(v => v.mix + '/' + v.mean).join(','));
  } catch (e) {
    set('error: ' + String((e && e.message) || e).slice(0, 160));
  }
})();
