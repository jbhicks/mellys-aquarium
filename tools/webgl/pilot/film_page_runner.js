// film_page_runner.js - MAIN-WORLD glue for pilot/swim_film_driver.js.
//
// WHY THIS EXISTS. Same law as rig_sweep_page_runner.js: page.evaluate is an ISOLATED world, so
// it cannot see window.__filmSwim, and a long film armed through injected inline scripts dies
// silently when the tool call that armed it times out (the moorish2 re-film stopped at 19/24 with
// state stuck at 'running' - the in-page promise was orphaned mid-await by the discarded call).
// A file injected as <script src> is independent of the caller's lifecycle: it waits for the
// bake fish, loads the driver, films all frames to the shot sink (:8082) and reports through
// documentElement.dataset - which the isolated world CAN read, because the DOM is shared.
//
// usage (injected by the agent): /tools/webgl/pilot/film_page_runner.js?id=<film tag>&amp=<0.615>
//   &bob=0.012&frames=24[&d=0.4&s=1.265]      on a  ?bake=<id>&frames=1  page
// Balance defaults {1,1} = the shipped rig; non-default ONLY from a level-held rig_tone_sweep row.
(async () => {
  const me = document.currentScript || { src: '' };
  const Q = new URLSearchParams((me.src.split('?')[1] || ''));
  const id = Q.get('id') || 'fish';
  const amp = +(Q.get('amp') || 0.615), bob = +(Q.get('bob') || 0.012);
  const frames = +(Q.get('frames') || 24);
  const balance = { d: +(Q.get('d') || 1), s: +(Q.get('s') || 1) };
  const set = t => { document.documentElement.dataset.filmstate = t; };
  try {
    set('waiting-fleet');
    let ok = false;
    for (let t = 0; t < 240 && !ok; t++) {          // 120 s ceiling: 28-41 MB loft GLBs stream slowly
      ok = window.__fleet && window.__fleet.length === 1;
      if (!ok) await new Promise(r => setTimeout(r, 500));
    }
    if (!ok) { set('error: bake fish never loaded (is the page ?bake=<id>&frames=1 ?)'); return; }
    set('installing-driver');
    await new Promise((res, rej) => {
      const s = document.createElement('script');
      s.src = '/tools/webgl/pilot/swim_film_driver.js';
      s.onload = res; s.onerror = () => rej(new Error('driver script failed to load'));
      document.head.appendChild(s);
    });
    set('running');
    const r = await window.__filmSwim(id, amp, bob, frames, balance);
    const bad = r.statuses.split(',').filter(x => x !== '200').length;
    set('done:' + r.frames + ' frames, ' + bad + ' non-200, balance ' + balance.d + '/' + balance.s);
  } catch (e) {
    set('error: ' + String((e && e.message) || e).slice(0, 160));
  }
})();
