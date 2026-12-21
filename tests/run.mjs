// Washington Road regression checks. Each check guards a bug that was fixed once and should stay fixed.
// Usage (from tests/):  npm install && npx playwright install chromium && npm test
//   npm test -- traffic band      run only checks whose name contains one of the words
//   CHROME_PATH=/path/to/chrome   use an installed Chrome instead of Playwright's
import { readFile, writeFile } from 'node:fs/promises';
import { execFileSync } from 'node:child_process';
import os from 'node:os';
import path from 'node:path';
import { ROOT, serve, launch, open } from './lib/harness.mjs';

const checks = [];
const check = (name, fn) => checks.push({ name, fn });
const assert = (cond, msg) => { if (!cond) throw new Error(msg) };

/* ---------- static ---------- */
check('syntax: game module parses', async () => {
  const html = await readFile(path.join(ROOT, 'index.html'), 'utf8');
  const scripts = [...html.matchAll(/<script type="module"[^>]*>([\s\S]*?)<\/script>/g)].map(m => m[1]);
  assert(scripts.length, 'no inline module script found');
  const f = path.join(os.tmpdir(), 'wr-module-check.mjs'); await writeFile(f, scripts[0]);
  execFileSync(process.execPath, ['--check', f], { stdio: 'pipe' });
});

/* ---------- traffic ---------- */
check('traffic: one speed per lane, nothing starts overlapping', async ({ browser, base }) => {
  const pg = await open(browser, base);
  let tot = { lanes: 0, mixed: 0, overlap: 0 };
  for (let k = 0; k < 8; k++) {
    await pg.evaluate("__wr.start('practice')");
    const r = await pg.evaluate(`(()=>{__wr.ensurePlans(450);const P=__wr.plans;const LEN={car:1.75,bus:3.35,psafe:1.75,prof:1,foot:.95,tour:3.2,band:7,fox:.7,truck:2.6,tea:2.6};let lanes=0,mixed=0,overlap=0;
      for(let r=0;r<450;r++){const p=P[r];if(!p||!p.movers||p.movers.length<2)continue;lanes++;const ms=p.movers;if(new Set(ms.map(m=>m.speed.toFixed(4))).size>1)mixed++;
        for(let i=0;i<ms.length;i++)for(let j=i+1;j<ms.length;j++){const a=ms[i],c=ms[j],S=a.span;let d=Math.abs(a.x0-c.x0)%S;d=Math.min(d,S-d);if(d<(a.len||LEN[a.kind])/2+(c.len||LEN[c.kind])/2)overlap++}}
      return {lanes,mixed,overlap}})()`);
    for (const key in tot) tot[key] += r[key];
  }
  assert(tot.lanes > 500, `only ${tot.lanes} multi-vehicle lanes generated`);
  assert(tot.mixed === 0, `${tot.mixed} lanes have vehicles at different speeds (they will drive through each other)`);
  assert(tot.overlap === 0, `${tot.overlap} vehicle pairs start out overlapping`);
  return `${tot.lanes} lanes`;
});

/* ---------- band ---------- */
check('band: appears about half as often as it is due', async ({ browser, base }) => {
  const pg = await open(browser, base);
  let bands = 0; const N = 8;
  for (let k = 0; k < N; k++) {
    await pg.evaluate("__wr.start('practice')");
    bands += await pg.evaluate(`(()=>{__wr.ensurePlans(400);let b=0;for(let r=0;r<400;r++)if(__wr.plans[r]&&__wr.plans[r].band)b++;return b})()`);
  }
  const avg = bands / N; // due ~every 28-43 rows from row ~20 => ~10 per 400 rows before halving
  assert(avg >= 2 && avg <= 8, `average ${avg} band lanes per 400 rows (expected ~5)`);
  return `${avg.toFixed(1)} per 400 rows`;
});

check('band: marching down the road never overlaps a car', async ({ browser, base }) => {
  const pg = await open(browser, base, '?at=poe');
  await pg.evaluate("window.__nodie=true;__wr.start('practice')"); await pg.step(10);
  await pg.evaluate('__wr.G.nextCharge=0;__wr.G.grace=0');
  let seen = 0, viol = 0, held = 0;
  for (let f = 0; f < 360; f++) {
    const r = await pg.evaluate(`(()=>{__wr.G.idle=0;__vc.step(1000/30);const ch=__wr.G.charge;if(!ch)return null;const back=-(ch.gz-3.4),front=-(ch.gz+3.1);let v=0;
      for(const L of __wr.lanes.values()){if(L.type!=='road'||L.row>back||L.row<front)continue;for(const m of L.movers)if(Math.abs(m.x-ch.cx)<m.half+.35)v++}return {v,hold:!!ch.hold}})()`);
    if (!r) { if (seen) break; continue }
    seen++; viol += r.v; held += r.hold;
  }
  assert(seen > 30, 'the band never spawned');
  assert(viol === 0, `${viol} frame-car overlaps with the band`);
  assert(held < seen * .6, `band spent ${held}/${seen} frames waiting at the curb`);
  return `${seen} frames, waited ${held}`;
});

/* ---------- shortcuts ---------- */
check('shortcut: ?at= lands on a car-free lane with a grace period', async ({ browser, base }) => {
  for (const q of ['?at=nassau', '?at=hall', '?at=prospect']) {
    const pg = await open(browser, base, q);
    await pg.evaluate("__wr.start('practice')"); await pg.step(1);
    const s = await pg.evaluate(`(()=>{const L=__wr.lanes.get(__wr.P.row);return {type:L.type,movers:L.movers.length,grace:__wr.G.grace}})()`);
    assert(s.type === 'grass' && s.movers === 0, `${q}: landed on ${s.type} with ${s.movers} movers`);
    assert(s.grace > 2.5, `${q}: grace ${s.grace}`);
    await pg.step(80); // ~2.7s standing still
    assert(await pg.evaluate('__wr.P.alive'), `${q}: died during the grace period`);
    await pg.context().close();
  }
});

/* ---------- phones ---------- */
check('mobile: info boxes never overlap each other or the HUD', async ({ browser, base }) => {
  const pg = await open(browser, base, '?at=prospect', { width: 390, height: 844, mobile: true });
  await pg.evaluate("window.__nodie=true;__wr.start('practice');__ap.on=true");
  let bad = 0, shown = 0;
  for (let f = 0; f < 240; f++) {
    const o = await pg.evaluate(`(()=>{__vc.step(1000/30);const ids=['#toast','#club','#loc'].filter(id=>{const e=document.querySelector(id);return e&&e.classList.contains('on')});
      const rs=ids.map(id=>document.querySelector(id).getBoundingClientRect());let hit=0;for(let i=0;i<rs.length;i++)for(let j=i+1;j<rs.length;j++){const a=rs[i],b=rs[j];if(a.left<b.right&&b.left<a.right&&a.top<b.bottom&&b.top<a.bottom)hit=1}
      const hud=document.querySelector('#zl')?.getBoundingClientRect(),t=document.querySelector('#toast'),tr=t.getBoundingClientRect();return {n:ids.length,hit:hit||(t.classList.contains('on')&&hud&&tr.top<hud.bottom?1:0)}})()`);
    bad += o.hit; shown += o.n > 0;
  }
  assert(shown > 20, 'no info boxes appeared on the Prospect stretch');
  assert(bad === 0, `${bad} frames with overlapping info boxes`);
  return `${shown} frames with boxes`;
});

/* ---------- multiplayer (simulated second player) ---------- */
const lobby = `(()=>{const R=__race.RACE;R.peer={destroy(){}};R.host=true;R.me='host';R.code='TEST1';__race.rAdd('host',{name:'Janet',skin:'frosh'});__race.rAdd('b',{name:'Tim',skin:'tiger'});__race.rRoom()})()`;
const go = `(()=>{const R=__race.RACE;R.racers=['host','b'];for(const p of R.players.values())Object.assign(p,{alive:true,row:0,x:0,max:0});document.querySelector('#race').classList.remove('on');__wr.start('race')})()`;

check('race: host can only start once every guest is ready', async ({ browser, base }) => {
  const pg = await open(browser, base);
  await pg.evaluate(lobby);
  assert(await pg.evaluate("document.querySelector('#rstart').disabled"), 'Start enabled before the guest is ready');
  await pg.evaluate("__race.rOnHost('b',{t:'ready',v:true})");
  assert(!(await pg.evaluate("document.querySelector('#rstart').disabled")), 'Start still disabled after the guest is ready');
});

check('race: racers bump instead of sharing a square', async ({ browser, base }) => {
  const pg = await open(browser, base);
  await pg.evaluate(lobby); await pg.evaluate(go); await pg.step(20);
  await pg.evaluate("(()=>{const p=__race.RACE.players.get('b');p.row=1;p.x=0})()"); await pg.step(6);
  await pg.evaluate("(()=>{const p=__race.RACE.players.get('b');p.row=2;p.x=0})()"); await pg.step(4);
  await pg.evaluate("__wr.move('up')"); await pg.step(8);
  await pg.evaluate("__wr.move('up')"); await pg.step(8);
  assert(await pg.evaluate('__wr.P.row') === 1, 'walked onto the other racer’s square');
  await pg.evaluate("__race.rBumped('b','right')"); await pg.step(8);
  assert(await pg.evaluate('__wr.P.x') === 1, 'being bumped did not shove one square');
});

check('race: after you crash you spectate, then see results', async ({ browser, base }) => {
  const pg = await open(browser, base);
  await pg.evaluate(lobby); await pg.evaluate(go); await pg.step(10);
  await pg.evaluate("__wr.die('car')");
  for (let i = 0; i < 90; i++) await pg.evaluate(`(()=>{const p=__race.RACE.players.get('b');p.row=${(i * .15).toFixed(2)};p.max=Math.round(p.row)})();__vc.step(1000/30)`);
  assert(await pg.evaluate('__race.G.state') === 'spectate', 'not spectating the other racer');
  await pg.evaluate("__race.RACE.players.get('b').alive=false"); await pg.step(40);
  assert(await pg.evaluate("document.querySelector('#dead').classList.contains('on')"), 'results screen did not open when the race ended');
});

check('race: other racers are drawn caught up to network delay', async ({ browser, base }) => {
  const pg = await open(browser, base);
  await pg.evaluate(lobby); await pg.evaluate(go); await pg.step(10);
  // Tim's update is 0.1s old when it arrives: his hop should start partway through, not from the beginning
  await pg.evaluate(`(()=>{const b=__race.RACE.players.get('b');__race.rState('b',{t:'s',r:0,x:0,a:1,m:0,sc:0,f:0,k:__race.rClock()-.1});})()`); await pg.step(3);
  await pg.evaluate(`__race.rState('b',{t:'s',r:1,x:0,a:1,m:1,sc:0,f:0,k:__race.rClock()-.1})`); await pg.step(1, 1); // 1ms: read where the hop starts
  const h = await pg.evaluate("__race.RACE.players.get('b').gh");
  assert(h && h.tr === 1, 'ghost did not start the hop');
  assert(h.t >= .5, `ghost hop started at ${h.t.toFixed(2)} (expected ≥0.5 with 0.1s delay)`);
  return `hop started at ${(h.t * 100).toFixed(0)}%`;
});

/* ---------- runner ---------- */
const only = process.argv.slice(2);
const todo = checks.filter(c => !only.length || only.some(w => c.name.includes(w)));
const { srv, base } = await serve();
const browser = await launch();
let fails = 0;
for (const c of todo) {
  const t0 = Date.now();
  try {
    const ctxs = browser.contexts().length;
    const note = await c.fn({ browser, base });
    for (const ctx of browser.contexts().slice(ctxs)) {
      for (const p of ctx.pages()) if (p.errors?.length) throw new Error('page errors: ' + p.errors.slice(0, 3).join(' | '));
      await ctx.close();
    }
    console.log(`PASS  ${c.name}${note ? `  (${note})` : ''}  ${((Date.now() - t0) / 1000).toFixed(0)}s`);
  } catch (e) {
    fails++; console.log(`FAIL  ${c.name}\n      ${e.message}`);
    for (const ctx of browser.contexts()) await ctx.close().catch(() => {});
  }
}
await browser.close(); srv.close();
console.log(`\n${todo.length - fails}/${todo.length} checks passed`);
process.exit(fails ? 1 : 0);
