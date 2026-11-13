// turn_page_runner.js - MAIN-WORLD glue for pilot/turn_film_driver.js.
// Same orphaned-promise law as film_page_runner.js (qwen.md 19/24 moorish2 lesson):
// a file injected as <script src> survives the arming tool call; it waits for the
// bake fish, loads the turn driver, POSTs the 3 yaw negatives B-turn-<id>-f0..2 to
// the shot sink (:8082) and reports through documentElement.dataset.
// usage: /tools/webgl/pilot/turn_page_runner.js?id=<film tag>&amp=<0.154>[&d=..&s=..]
//   on a ?bake=<id>&frames=1 page. AMP = 25% of the species swim uAmp (driver law).
// Balance defaults {1,1} = the shipped rig; non-default ONLY from a level-held
// rig_tone_sweep row - and it MUST equal the balance used for that species' swim film.
(async () => {
  const me = document.currentScript || { src: '' };
  const Q = new URLSearchParams((me.src.split('?')[1] || ''));
  const id = Q.get('id') || 'fish';
  const amp = +(Q.get('amp') || 0.615 * 0.25);
  const balance = { d: +(Q.get('d') || 1), s: +(Q.get('s') || 1) };
  const set = t => { document.documentElement.dataset.turnstate = t; };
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
      s.src = '/tools/webgl/pilot/turn_film_driver.js';
      s.onload = res; s.onerror = () => rej(new Error('turn driver failed to load'));
      document.head.appendChild(s);
    });
    set('running');
    const r = await window.__filmTurn(id, amp, balance);
    const bad = r.statuses.split(',').filter(x => x !== '200').length;
    set('done:' + r.statuses + ', widths ' + r.widths.join('/') + ', balance ' + balance.d + '/' + balance.s + (bad ? ' -- ' + bad + ' NON-200' : ''));
  } catch (e) {
    set('error: ' + String((e && e.message) || e).slice(0, 160));
  }
})();
