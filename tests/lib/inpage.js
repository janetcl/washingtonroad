// Virtual clock + autopilot injected before the game loads.
(() => {
  const realRAF = window.requestAnimationFrame.bind(window);
  const realST = window.setTimeout.bind(window), realCT = window.clearTimeout.bind(window);
  const realSI = window.setInterval.bind(window), realCI = window.clearInterval.bind(window);
  const realNow = performance.now.bind(performance);
  const VC = { on: false, base: 0, vt: 0, raf: [], timers: [], tid: 1e6, fid: 1 };
  window.__vc = VC;
  performance.now = () => VC.on ? VC.base + VC.vt : realNow();
  window.requestAnimationFrame = cb => { if (!VC.on) return realRAF(cb); const id = VC.fid++; VC.raf.push({ id, cb }); return id; };
  const realCAF = window.cancelAnimationFrame.bind(window);
  window.cancelAnimationFrame = id => { VC.raf = VC.raf.filter(r => r.id !== id); try { realCAF(id) } catch {} };
  window.setTimeout = (cb, ms, ...a) => { if (!VC.on) return realST(cb, ms, ...a); const id = VC.tid++; VC.timers.push({ id, at: VC.vt + (+ms || 0), cb, a }); return id; };
  window.clearTimeout = id => { VC.timers = VC.timers.filter(t => t.id !== id); realCT(id); };
  window.setInterval = (cb, ms, ...a) => { if (!VC.on) return realSI(cb, ms, ...a); const id = VC.tid++; VC.timers.push({ id, at: VC.vt + (+ms || 0), cb, a, every: Math.max(1, +ms || 0) }); return id; };
  window.clearInterval = id => { VC.timers = VC.timers.filter(t => t.id !== id); realCI(id); };
  VC.enable = () => { VC.base = realNow(); VC.vt = 0; VC.on = true; };
  VC.step = ms => {
    VC.vt += ms;
    for (let guard = 0; guard < 200; guard++) {
      VC.timers.sort((a, b) => a.at - b.at);
      const t = VC.timers[0]; if (!t || t.at > VC.vt) break;
      if (t.every) t.at += t.every; else VC.timers.shift();
      try { typeof t.cb === 'function' ? t.cb(...t.a) : eval(t.cb) } catch (e) { console.error('vc timer', e) }
    }
    try { window.__ap && window.__ap.tick(ms / 1000) } catch (e) { console.error('ap', e) }
    const q = VC.raf; VC.raf = [];
    const now = VC.base + VC.vt;
    for (const r of q) try { r.cb(now) } catch (e) { console.error('vc raf', e) }
  };

  // ---- autopilot ----
  const AP = { on: false, wait: 0, hops: 0, script: [], wantDie: false };
  window.__ap = AP;
  const PAD = 0.32;
  function vel(m, dt) {
    let v = m.speed;
    if (m._px !== undefined && dt > 0) { const mv = (m.x - m._px) / dt; if (Math.abs(mv) < 40) v = mv; else if (m._v !== undefined) v = m._v; }
    m._v = v; m._px = m.x;
  }
  function danger(lanes, row, x, t0, t1) {
    const L = lanes.get(row); if (!L) return true;
    if (L.type === 'water') return false;
    for (const m of L.movers) {
      const v = m._v ?? m.speed;
      for (let t = t0; t <= t1 + 1e-6; t += 0.04) {
        const xm = m.x + v * t;
        if (Math.abs(xm - x) < m.half + 0.24 + PAD) return true;
      }
    }
    return false;
  }
  function raft(lanes, row, x, t) {
    const L = lanes.get(row); if (!L) return null;
    return L.movers.find(m => Math.abs(m.x + (m._v ?? m.speed) * t - x) < m.half - 0.38) || null;
  }
  AP.tick = dt => {
    const w = window.__wr; if (!w) return;
    const G = w.G, P = w.P, lanes = w.lanes;
    for (const L of lanes.values()) for (const m of L.movers) vel(m, dt);
    if (!AP.on || G.state !== 'play' || !P || !P.alive) return;
    if (P.t < 1 || P.jt > 0) return;
    AP.wait -= dt; if (AP.wait > 0) return;
    const C = 5, dur = P.dur || 0.12;
    const x0 = P.ride ? P.ride.x + P.rideOff : P.x, row = P.row, L0 = lanes.get(row);
    const onWater = L0 && L0.type === 'water';
    if (AP.wantDie) {   // walk into the next road deliberately
      const up = lanes.get(row + 1);
      if (up && up.type !== 'water' && up.movers.length) {
        const hit = up.movers.some(m => { const v = m._v ?? m.speed; const xm = m.x + v * (dur * 0.9); return Math.abs(xm - Math.round(x0)) < m.half + 0.1 });
        if (hit) { w.move('up'); return }
        AP.wait = 0.02; return;
      }
    }
    const curSafe = onWater ? (Math.abs(x0) < C - 0.4) : !danger(lanes, row, x0, 0, 0.55);
    const cand = [];
    for (const [d, dr, dx] of [['up', 1, 0], ['left', 0, -1], ['right', 0, 1]]) {
      const tr = row + dr; const T = lanes.get(tr); if (!T) continue;
      let tx = x0 + dx; if (T.type !== 'water') tx = Math.round(tx);
      if (Math.abs(tx) > C + 0.3) continue;
      if (T.type !== 'water' && T.blocked && T.blocked.has(Math.round(tx))) continue;
      let ok;
      if (T.type === 'water') ok = !!raft(lanes, tr, tx, dur) && (dr === 0 || onWater || !danger(lanes, row, x0, 0, dur * 0.6));
      else ok = !danger(lanes, tr, tx, dur * 0.25, dur + 0.6) && (dr === 0 || onWater || !danger(lanes, row, x0, 0, dur * 0.6));
      // look one lane further for "up" so we don't hop into a trap
      if (ok && d === 'up' && T.type !== 'water') { const N = lanes.get(tr + 1); if (N && N.type === 'water' && !raft(lanes, tr + 1, tx, 0.9) && !raft(lanes, tr + 1, tx, 0.4)) ok = ok && !danger(lanes, tr, tx, 0, 1.4) }
      cand.push({ d, ok, tx });
    }
    const up = cand.find(c => c.d === 'up');
    // steer around landmarks: if the square ahead is blocked, head for the nearest open column
    { const N = lanes.get(row + 1); if (N && N.type !== 'water' && N.blocked && N.blocked.has(Math.round(x0))) {
        let best = null; for (let c = -C; c <= C; c++) if (!N.blocked.has(c) && !(L0 && L0.blocked && L0.blocked.has(c)) && (best === null || Math.abs(c - x0) < Math.abs(best - x0))) best = c;
        if (best !== null) { AP.tx = best; const dir = best > x0 ? 'right' : 'left', lat = cand.find(c => c.d === dir); if (lat && lat.ok) { w.move(dir); AP.wait = 0.05; return } AP.wait = 0.03; return } } }
    if (AP.style && !onWater) {
      AP.since = (AP.since || 0) + 1;
      if (AP.tx === undefined || Math.abs(x0 - AP.tx) < 0.5) AP.tx = (Math.random() < 0.5 ? -1 : 1) * (2 + Math.floor(Math.random() * 2));
      const dir = AP.tx > x0 ? 'right' : 'left', lat = cand.find(c => c.d === dir);
      const upOk = up && up.ok;
      if (lat && lat.ok && (!upOk ? true : Math.random() < 0.18 && AP.lastLat !== AP.hops)) { AP.lastLat = AP.hops; w.move(dir); AP.wait = 0.04; return }
      if (curSafe && (!upOk ? Math.random() < 0.25 : Math.random() < 0.1) && performance.now() - (AP.lastJump || 0) > 1400) { AP.lastJump = performance.now(); window.dispatchEvent(new KeyboardEvent('keydown', { code: 'Space', key: ' ' })); AP.wait = 0.5; return }
    }
    if (up && up.ok) { w.move('up'); AP.hops++; AP.wait = 0.06 + Math.random() * 0.14; return }
    if (curSafe && G.idle < 2.6) { AP.wait = 0.03; return }
    const lat = cand.filter(c => c.d !== 'up' && c.ok).sort((a, b) => Math.abs(a.tx) - Math.abs(b.tx));
    if (lat.length) { w.move(lat[0].d); AP.wait = 0.05; return }
    if (!curSafe && up) { w.move('up'); return }
    AP.wait = 0.03;
  };
})();
