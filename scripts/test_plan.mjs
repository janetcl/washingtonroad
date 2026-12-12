// Playwright test plan for Washington Road (new/).
// Run: node /Users/janetcl/washington_road/scripts/test_plan.mjs
import { existsSync, mkdirSync } from 'node:fs';
import { createRequire } from 'node:module';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const PW = '/Users/janetcl/cutline-reels-studio/node_modules/playwright';
let chromium;
if (existsSync(PW + '/index.mjs')) ({ chromium } = await import(PW + '/index.mjs'));
else ({ chromium } = createRequire(import.meta.url)(PW));

const URL = 'http://localhost:8426/new/';
const HERE = path.dirname(fileURLToPath(import.meta.url));
const SHOTS = path.join(HERE, 'shots');
mkdirSync(SHOTS, { recursive: true });
const shots = [];
const errors = [];
const shot = async (page, name) => { const p = path.join(SHOTS, name); await page.screenshot({ path: p }); shots.push(p); console.log('  shot', p); };
const sleep = ms => new Promise(r => setTimeout(r, ms));

const browser = await chromium.launch({
  channel: 'chrome', headless: true,
  args: ['--use-angle=metal', '--enable-gpu', '--ignore-gpu-blocklist'],
});

function watch(page, label) {
  page.on('console', m => { if (m.type() === 'error') errors.push(`[${label} console] ${m.text()}`); });
  page.on('pageerror', e => errors.push(`[${label} pageerror] ${e.message}`));
}
async function boot(page) {
  await page.goto(URL, { waitUntil: 'load' });
  await page.waitForFunction(() => window.__wr && window.__wr.G && window.__wr.G.state === 'title', null, { timeout: 30000 })
    .catch(() => page.waitForFunction(() => !!window.__wr, null, { timeout: 10000 }));
  await sleep(1500);
}
async function fps(page, label) {
  const n = await page.evaluate(() => new Promise(res => { let c = 0; const t0 = performance.now();
    const f = () => { c++; if (performance.now() - t0 < 3000) requestAnimationFrame(f); else res(c / ((performance.now() - t0) / 1000)); };
    requestAnimationFrame(f); }));
  console.log(`  FPS (${label}, informational): ${n.toFixed(1)}`);
}

// In-page bot: hop up to `target` row, avoiding obvious deaths. Returns {status,row,death}.
const BOT = async ({ target, budgetMs }) => {
  const w = window.__wr, G = w.G;
  const wait = ms => new Promise(r => setTimeout(r, ms));
  const t0 = performance.now();
  const px = () => { const P = w.P; return P.ride ? P.ride.x + P.rideOff : P.x; };
  const hopDone = async () => { for (let i = 0; i < 60 && w.P.t < 1 && G.state === 'play'; i++) await wait(10); };
  // Any non-shell mover within (half + margin) of x at any point in the next `horizon` seconds?
  const threat = (L, x, horizon, margin) => (L.movers || []).some(m => {
    if (m.kind === 'shell') return false;
    const sp = m.speed || 0;
    for (let dt = 0; dt <= horizon; dt += 0.04) if (Math.abs(m.x + sp * dt - x) < m.half + margin) return true;
    return false;
  });
  const shellOK = (L, x) => (L.movers || []).some(m => m.kind === 'shell' &&
    Math.abs(m.x - x) < m.half - 0.25 && Math.abs(m.x + (m.speed || 0) * 0.2 - x) < m.half - 0.25);
  const safeAt = (L, x, horizon = 0.5) => {
    if (!L) return true;
    if (L.type === 'water') return Math.abs(x) < 5.5 && shellOK(L, x);
    if (L.type === 'grass' && L.blocked && L.blocked.has(Math.round(x))) return false;
    return !threat(L, Math.round(x), horizon, 0.7);
  };
  let waitedSince = performance.now();
  while (w.P.row < target) {
    if (G.state !== 'play') return { status: 'dead', row: w.P.row, death: G.death };
    if (performance.now() - t0 > budgetMs) return { status: 'timeout', row: w.P.row };
    const cx = px(), row = w.P.row;
    const here = w.lanes.get(row), next = w.lanes.get(row + 1), prev = w.lanes.get(row - 1);
    const onWater = here && here.type === 'water';
    const sx = d => onWater ? cx + d : Math.round(cx) + d;
    if (safeAt(next, cx)) { w.move('up'); await hopDone(); waitedSince = performance.now(); continue; }
    const hereDanger = here && here.type !== 'water' && here.type !== 'grass' && threat(here, Math.round(cx), 0.45, 0.45);
    // Prefer a sideways step that lines up a safe hop up next tick.
    let acted = false;
    for (const [d, dx] of [['left', -1], ['right', 1]]) {
      const x2 = sx(dx);
      if (Math.abs(x2) > 6 || (here && here.type === 'grass' && here.blocked.has(Math.round(x2)))) continue;
      if (here && here.type !== 'water' && !safeAt(here, x2, 0.4)) continue;
      if (onWater) continue; // stepping sideways on a shell is risky; just ride
      if (safeAt(next, x2, 0.7) || hereDanger) { w.move(d); await hopDone(); acted = true; break; }
    }
    if (!acted && hereDanger && prev && row - 1 >= G.maxRow - 3 && safeAt(prev, cx, 0.4)) { w.move('down'); await hopDone(); acted = true; }
    if (!acted && onWater && Math.abs(cx) > 5.3) { w.move('up'); await hopDone(); continue; } // about to be swept off
    if (performance.now() - waitedSince > 7000) { w.move('up'); await hopDone(); waitedSince = performance.now(); continue; } // idle death at 10s
    if (!acted) await wait(30);
  }
  return { status: 'ok', row: w.P.row };
};

let maxRow = 0; const deaths = []; let deadShot = false;
try {
  // ---------- Desktop ----------
  console.log('Desktop 1440x900');
  const ctx = await browser.newContext({ viewport: { width: 1440, height: 900 } });
  const page = await ctx.newPage(); watch(page, 'desktop');
  await boot(page);
  await shot(page, '01-title-desktop.png');
  await page.click('#play'); await sleep(2000);
  await shot(page, '02-play-start.png');
  await fps(page, 'desktop play');

  const stops = [[26, '03-poe.png'], [56, '04-science-row.png'], [91, '05-frist.png'], [131, '06-nassau-street.png'], [186, '07-nassau-hall.png']];
  const deadline = Date.now() + 6 * 60 * 1000;
  let si = 0;
  while (si < stops.length && Date.now() < deadline) {
    const [row, name] = stops[si];
    const r = await page.evaluate(BOT, { target: row, budgetMs: Math.max(1000, deadline - Date.now()) });
    maxRow = Math.max(maxRow, r.row);
    if (r.status === 'ok') { await sleep(600); await shot(page, name); si++; continue; }
    if (r.status === 'timeout') { console.log(`  bot timed out at row ${r.row}`); break; }
    deaths.push(`${r.death}@row${r.row}`);
    console.log(`  died (${r.death}) at row ${r.row}; restarting`);
    await page.waitForFunction(() => window.__wr.G.state === 'dead', null, { timeout: 8000 }).catch(() => {});
    if (!deadShot) { await sleep(500); await shot(page, '08-dead-bot.png'); deadShot = true; }
    await sleep(1800); // #again ignores input briefly after death
    // First retry via the real #again button; later retries use practice mode so the
    // lane layout changes (the daily seed + time-based traffic replays the same death).
    if (deaths.length === 1) await page.click('#again').catch(() => page.evaluate(() => window.__wr.start(window.__wr.G.mode)));
    else await page.evaluate(() => window.__wr.start('practice'));
    await sleep(1200);
    // Skip stops already captured; aim straight at the next uncaptured one.
    si = 0;
    while (si < stops.length && shots.some(s => s.endsWith(stops[si][1]))) si++;
  }
  console.log(`Bot: max row reached ${maxRow}; deaths: ${deaths.join(', ') || 'none'}`);

  // Forced death screen
  await page.evaluate(() => { const w = window.__wr; if (w.G.state !== 'play') w.start('practice'); });
  await sleep(1500);
  await page.evaluate(() => window.__wr.die('prof'));
  await sleep(2200);
  await shot(page, '08-dead.png');
  const dt = await page.evaluate(() => ({ dh: document.querySelector('#dh')?.textContent, dq: document.querySelector('#dq')?.textContent, share: document.querySelector('#share')?.textContent }));
  console.log('Death texts:', JSON.stringify(dt, null, 2));
  await ctx.close();

  // ---------- Mobile ----------
  console.log('Mobile 390x844');
  const mctx = await browser.newContext({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, isMobile: true, hasTouch: true });
  const mp = await mctx.newPage(); watch(mp, 'mobile');
  await boot(mp);
  await shot(mp, '09-title-mobile.png');
  await mp.click('#play'); await sleep(2000);
  await shot(mp, '10-play-mobile.png');
  await fps(mp, 'mobile play');
  await mctx.close();
} catch (e) {
  errors.push('[script] ' + (e.stack || e.message));
} finally {
  await browser.close();
}

console.log('\nScreenshots:\n' + shots.map(s => '  ' + s).join('\n'));
console.log(`\nErrors (${errors.length}):`);
for (const e of errors) console.log('  ' + e);
process.exit(errors.length ? 1 : 0);
