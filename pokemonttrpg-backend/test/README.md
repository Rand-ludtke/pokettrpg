# Battle tests

They start a private server on their own port and never touch the live one.

| Command (from `pokemonttrpg-backend`) | What it checks |
| --- | --- |
| `node test/battle-network.test.js` | Lost connections, refreshes, second tabs, late messages, 20 battles with constant drops |
| `node test/map-room.test.js` | Battle maps survive drops, empty rooms and restarts; tokens stay on the map |
| `node test/fangame-effects.test.js` | EVs/natures arrive, Mega Stones, every fan-game ability and move |
| `node ../tauri-app/scripts/sync-battle-dex.mjs --check` | App and battle server show the same dex |
| `node test/all-dex-soak.js 100 doubles` | Random teams from the whole dex (first run `node ../tauri-app/scripts/sync-battle-dex.mjs --dump test/.app-dex.json`) |

After changing dex data, run `node scripts/sync-battle-dex.mjs` in `tauri-app`.

Server fixes go in `src/server/index.ts`; build with `npx tsc -p tsconfig.json --outDir <temp>` and copy
`<temp>/server/index.js` to `dist/server/index.js`. The type errors about missing modules are expected:
those source files are not in the repository. `dist/sync-ps-engine.js` and `dist/data/*-handlers.js` are edited by hand.
