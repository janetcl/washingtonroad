# Washington Road regression checks

Each check guards a bug that was fixed once and should stay fixed. Run them before pushing a gameplay change.

```bash
cd tests
npm install
npx playwright install chromium   # first time only
npm test                          # all checks, exits 1 if any fail
npm test -- race band             # only checks whose name contains "race" or "band"
```

Runs fully offline: three.js comes from `tests/node_modules`, Google Fonts are skipped, and the game runs on a
virtual clock (`lib/inpage.js`), so results don't depend on your machine's speed. `CHROME_PATH=/path/to/chrome`
uses an installed Chrome instead of Playwright's.

| Check | Guards against |
|---|---|
| syntax | a typo that stops the whole game from loading |
| traffic | cars and buses driving through each other |
| band frequency | the band showing up too often (should be ~half as often as it's due) |
| band crossing | the band marching through cars |
| shortcut | `?at=` links dropping you somewhere you die instantly |
| mobile | info boxes overlapping each other or the HUD on phones |
| race: ready | the host starting before guests tap I'm ready |
| race: bump | racers sharing a square instead of bumping |
| race: spectate | being stuck on your crash instead of watching the race |
| race: delay | other racers drawn a beat behind (looks like they run through cars) |

Multiplayer checks use a simulated second player inside one browser; they don't test real networking.
If a check fails because `index.html` changed shape (e.g. `function raceTick(dt){` was renamed), update `lib/harness.mjs`.
