# `faber-emit-wasm`

Pure-Faber external emitter plugin targeting WebAssembly 1.0 (`.wasm` binary) with a unified zero-dependency JavaScript host (`runtime/core.mjs`, `runtime/browser.mjs`, `runtime/host.mjs`).

## Capabilities

- **Target**: `wasm`
- **Output extension**: `.wasm` (direct binary encoding — no external `wat2wasm` required)
- **Input tier**: `["hir"]` (schema `159`)
- **Host ABI**:
  - `faber_rt_v1`: diagnostics, printing, assertions, traps, full text/string suite, formatting, options, lists/arrays, maps, sets, arbitrary-precision `inf` integers
  - `faber_aggregate`: `genus_id`, `struct_<n>`, `field_i32_to_<carrier>`, `set_field_i32_<carrier>`
  - `tela` / `web` browser seams (closed set): `dom.scope`, `dom.text_set`, `canvas2d.context`, `canvas2d.fill_rect`, `audio.context`, `audio.play`, `audio.on_ended`
  - `faber_external`: bind only via `options.external` aliases; otherwise refuse by identity

## Running

```bash
faber emit --target wasm program.fab -o program.wasm
```

Execute the emitted `.wasm` module in Node or a browser via `instantiateFaber`:

```js
import { instantiateFaber } from "./runtime/browser.mjs"; // or ./runtime/host.mjs

const { exports } = instantiateFaber(wasmBytes, {
  onDiagnostic: (line) => console.log(line),

  // Closed tela|web seams — flat or nested under the module name.
  seams: {
    // Flat (shared by tela and web):
    dom: {
      scope: (selector) => document.querySelector(selector),
      text_set: (node, text) => { node.textContent = text; },
    },
    canvas2d: {
      context: (canvas) => canvas.getContext("2d"),
      fill_rect: (ctx, x, y, w, h) => ctx.fillRect(x, y, w, h),
    },
    audio: {
      context: () => new AudioContext(),
      play: (ctx, samples /* Float64Array */) => { /* enqueue */ },
      on_ended: (ctx, cb) => { /* register cb */ },
    },
    // Or nested: seams: { tela: { dom: { scope, text_set }, ... } }
  },

  // Optional sibling-alias surface for faber_external::* imports.
  external: {
    // sibling_hook: (arg) => { ... },
  },
});

(exports.incipit ?? exports.main)();
```

### Seam / external fail-closed identities

| Condition | Error |
| --- | --- |
| Unknown `tela`/`web` field (not in closed set) | `host does not implement: <mod>::<field>` |
| Closed seam field with no provider function | `host seam provider missing: <mod>::<field>` |
| `faber_external::<name>` without `options.external[name]` | `host faber_external refused: <name>` |
| Existing `WebAssembly.Instance` passed in | `TypeError` |

Providers receive decoded host values (JS strings, seam objects, `Float64Array` views over exported `memory`, and callbacks via exported `faber_callables` when present).

## Verification

```bash
python3 wasm/tests/verify.py          # fixtures + contract + seams_host.mjs
node wasm/tests/seams_host.mjs        # GAP-HOST-2 seam proofs alone
```
