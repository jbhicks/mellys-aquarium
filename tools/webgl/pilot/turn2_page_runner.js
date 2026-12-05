// turn2_page_runner.js - MAIN-WORLD glue for pilot/turn_film_driver.js filmTurn2.
// Same orphaned-promise law as turn_page_runner.js (the moorish2 19/24 lesson): a
// <script src> file survives the arming tool call; it waits for the bake fish,
// loads the driver, POSTs the 5 yaw negatives <prefix>-f0..4 to the shot sink
// (:8082) and reports state AND the per-pose measurement JSON through
// documentElement.dataset (the isolated world can read the shared DOM).
// usage: /tools/webgl/pilot/turn2_page_runner.js?id=<film tag>&amp=<0.154>
//   [&ys=0,22.5,45,67.5,90][&prefix=B2-turn-<tag>][&d=..&s=..]  on a ?bake=<id>&frames=1 page.
// AMP = 25% of the species swim uAmp (turn convention). Balance defaults {1,1} =
// the shipped rig; non-default ONLY from a level-held rig_tone_sweep row, and it
// MUST equal the balance used for that species' swim film.
// v1 turn_page_runner.js / filmTurn are the untouched legacy/control path.
(async () => {
  const me = document.currentScript || { src: '' };
  const Q = new URLSearchParams((me.src.split('?')[1] || ''));
  const id = Q.get('id') || 'fish';
  const amp = +(Q.get('amp') || 0.615 * 0.25);
  const ys = (Q.get('ys') || '0,22.5,45,67.5,90').split(',').map(Number);
  const prefix = Q.get('prefix') || ('B2-turn-' + id);
  const balance = { d: +(Q.get('d') || 1), s: +(Q.get('s') || 1) };
  // FISH-MOVE-06 opt-in. Absent = 1.0 = the full commanded yaw this rig has filmed at since 83956f1.
  // `bend=0` is the RIGID (pre-bend) film and must survive the round trip: test null, not truthiness,
  // because the query value is a string ("0" is truthy in JS but falsy in the Python that sends it).
  if (Q.get('bend') !== null) balance.bend = +Q.get('bend');
  const set = t => { document.documentElement.dataset.turn2state = t; };
  try {
    set('waiting-fleet');
    let ok = false;
    for (let t = 0; t < 240 && !ok; t++) {          // 120 s ceiling: 30+ MB loft GLBs stream slowly
      ok = window.__fleet && window.__fleet.length === 1;
      if (!ok) await new Promise(r => setTimeout(r, 500));
    }
    if (!ok) { set('error: bake fish never loaded (is the page ?bake=<id>&frames=1 ?)'); return; }
    set('installing-driver');
    await new Promise((res, rej) => {
      const s = document.createElement('script');
      s.src = '/tools/webgl/pilot/turn_film_driver.js';
      s.onload = res; s.onerror = () => rej(new Error('turn2 driver failed to load'));
      document.head.appendChild(s);
    });
    set('running');
    const r = await window.__filmTurn2(id, amp, ys, prefix, balance);
    const bad = r.statuses.split(',').filter(x => x !== '200').length;
    set('done:' + r.statuses + (bad ? ' -- ' + bad + ' NON-200' : '') + ' ' + JSON.stringify(r.poses));
  } catch (e) {
    set('error: ' + String((e && e.message) || e).slice(0, 200));
  }
})();
